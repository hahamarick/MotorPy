import sys
import os
sys.path.append(os.getcwd().replace('\\MotorDiagnosis', ''))

from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
from MotorDiagnosis.MotorDiagnosisImpl import HBaseSource
from MotorDiagnosis.MotorDiagnosisImpl import SQLSource
import numpy as np
import pandas as pd
import requests
import datetime
import time

def __transformData(df):
    TagName = df.name
    VariableList = df.values
    TimeStamps = []

    TagVariableName = TagName
    rawdata = np.zeros((VariableList.shape[0]), dtype=np.float32)
    for i in range(VariableList.shape[0]):
        timestamp = df.index[i]
        TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
        rawdata[i,] = np.array(VariableList[i])

    return TimeStamps, TagVariableName, rawdata

def __lineNotify(token, msg):
    url = "https://notify-api.line.me/api/notify"
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    payload = {'message': msg}
    r = requests.post(url, headers=headers, params=payload)
    return r.status_code

def Convert(msgs):
    retMsg = ''
    for idx in range(len(msgs)):
        if idx == len(msgs) - 1:
            retMsg = retMsg + "{}".format(msgs[idx])
        else:
            retMsg = retMsg + "{}".format(msgs[idx]) + ", "
    return retMsg

if __name__ == '__main__':
    token = 'pZqsM3SaogZZXr8fJaFuPMLJnkNajRy1aQLC74Kke14'
    xmlFileName = r'C:\Users\970360\PycharmProjects\MotorPy/config.xml'

    SamplingNumbers = 6
    config = Configure()
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    TestFlag = False
    LineFlag = True
    timestamp = datetime.datetime(2019, 7, 23, 14, 0, 0)

    while True:
        msg = []
        if not TestFlag:
            timestamp = timestamp = datetime.datetime.now()
        currenttime = timestamp.strftime('%Y-%m-%d %H:%M:%S')

        ## get TagList from SQL
        tablename = 'tbl_Device_Tag'
        tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name', 'Limit_AB', 'Limit_BC', 'Limit_CD', 'Vibration_SPC']
        dfSQL = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)

        ## parse TagList
        Device_Sys_ID_TotalNumbers = pd.value_counts(dfSQL.Device_Sys_ID).keys().values.tolist()
        msg_nodata = []
        msg_zero = []
        print("{} : TESTING DATA................".format(currenttime))
        for Device_Sys_ID in Device_Sys_ID_TotalNumbers:
            tags = dfSQL[(dfSQL['Device_Sys_ID'] == Device_Sys_ID) & (dfSQL['Vibration_SPC'] == True)]['TagName'].values.tolist()
            for idx, tag in enumerate(tags):
                # print("{} : GET DEVICE ID = {}, Tag = {} DATA".format(currenttime, Device_Sys_ID, tag))
                dfHbase = hbasesource.getRangeDataFromHbase(tag, timestamp, float(config.samplingTimeMin), SamplingNumbers)
                if dfHbase is None:
                    msg_nodata.append(tag)
                else:
                    TimeStamps, TagVariableName, rawdata = __transformData(dfHbase[tag])
                    if np.mean(rawdata) == 0 and np.std(rawdata) == 0:
                        msg_zero.append(tag)

        if msg_nodata != []:
            msg = Convert(msg_nodata)
            msg = ("{} : TAG IS NO DATA = {}".format(currenttime, msg))
            print(msg)
            if LineFlag:
                __lineNotify(token, msg)

        if msg_zero != []:
            msg = Convert(msg_zero)
            msg = ("{} : TAG DATA IS ZERO = {}".format(currenttime, msg))
            print(msg)
            if LineFlag:
                __lineNotify(token, msg)

        timestamp = timestamp + datetime.timedelta(minutes=config.samplingTimeMin)
        if TestFlag:
            time.sleep(1)
        else:
            time.sleep(config.samplingTime)