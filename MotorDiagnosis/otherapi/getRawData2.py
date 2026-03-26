import sys
import os

sys.path.append(os.getcwd().replace('\\MotorDiagnosis\\otherapi', ''))

from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
from MotorDiagnosis.MotorDiagnosisImpl import HBaseSource
from MotorDiagnosis.MotorDiagnosisImpl import SQLSource
import datetime
import numpy as np
import pandas as pd
import os


def __transformData(df, Parameter_Name):
    TagName = df.name
    VariableList = df.values
    TagVariableName = []
    TimeStamps = []

    if Parameter_Name == 'Feature_Spectrum':
        rawdata = np.zeros((VariableList.shape[0], 33), dtype=np.float32)
        for i in range(VariableList.shape[0]):
            if i == 0:
                for k in range(int(len(VariableList[i].split(',')) / 3)):
                    TagVariableName.append(TagName + '_' + np.str(np.float(VariableList[i].split(',')[k])) + 'X')

            timestamp = df.index[i]
            TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
            rawdata[i,] = np.array(VariableList[i].split(',')[66:99])
    else:
        TagVariableName = TagName
        rawdata = np.zeros((VariableList.shape[0]), dtype=np.float32)
        for i in range(VariableList.shape[0]):
            timestamp = df.index[i]
            TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
            rawdata[i,] = np.array(VariableList[i])

    return TimeStamps, TagVariableName, rawdata


if __name__ == '__main__':
    ## get HBase data
    # timestamp = datetime.datetime.now()
    timestamp = datetime.datetime(2019, 6, 22, 0, 0, 0)  # test
    SamplingNumbers = int(1 * 10)
    Parameter_Name_list = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing']

    xmlFileName = r'C:\Users\User\Documents\workspace\python\MotorPy\config.xml'
    config = Configure(xmlFileName)
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    ## get TagList from SQL or csv file
    SQL_flag = False
    if SQL_flag == True: 
        tablename = 'tbl_Device_Tag'
        tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name']
        dfs = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)
    else:
        dfs = pd.read_csv('tag_info.csv', index_col=0)

    ## parse TagList
    Device_Sys_ID_TotalNumbers = pd.value_counts(dfs.Device_Sys_ID).keys().values.tolist()
    for Device_Sys_ID in Device_Sys_ID_TotalNumbers:
        if not (Device_Sys_ID in [9031]):    
            continue

        print("GET DEVICE = {} DATA".format(Device_Sys_ID))
        try:
            dfAll = None
            for Parameter_Name in Parameter_Name_list:
                print("Get MachineID = {}, ParameterName = {} rawdata".format(Device_Sys_ID, Parameter_Name))
                tags = dfs[(dfs['Device_Sys_ID'] == Device_Sys_ID) & (dfs['Parameter_Name'] == Parameter_Name)][
                    'TagName'].values.tolist()
                # df = hbasesource.getRangeDataFromHbase(tags, timestamp, float(config.samplingTime / 60), SamplingNumbers)

                df = pd.DataFrame()
                for tag in tags:
                    ret = hbasesource.getRangeDataFromHbase(tag, timestamp, float(config.samplingTime / 60), SamplingNumbers)
                    if ret is None:
                        print("TagName = {} IS NO DATA".format(tag))
                        continue
                    ret = ret if Parameter_Name == 'Feature_Spectrum' else ret.apply(pd.to_numeric)
                    ret = ret.resample("10min").first().fillna(method='ffill')
                    if df.empty:
                        df = ret
                    else:
                        df = pd.merge(df, ret, left_index=True, right_index=True)

                DataSet = []
                TagVariableNameSet = []
                TimeStamps = []
                if tags != [] or len(tags) != 0:
                    tags = df.columns.to_list()
                for idx, tag in enumerate(tags):
                    TimeStamps, TagVariableName, rawdata = __transformData(df[tag], Parameter_Name)
                    if len(rawdata.shape) <= 1:
                        rawdata = rawdata.reshape(rawdata.shape[0], 1)

                    if idx == 0:
                        TagVariableNameSet = TagVariableName
                        DataSet = rawdata
                    else:
                        TagVariableNameSet = np.hstack((TagVariableNameSet, TagVariableName))
                        if DataSet == []:
                            DataSet = rawdata
                        else:
                            DataSet = np.hstack((DataSet, rawdata))

                df = pd.DataFrame(DataSet, index=TimeStamps, columns=TagVariableNameSet)
                if dfAll is None or dfAll.empty:
                    dfAll = df
                else:
                    dfAll = pd.merge(dfAll, df, left_index=True, right_index=True)

            ## 儲存數據
            csvFileName = os.path.join(str(Device_Sys_ID) + '.csv')
            dfAll.to_csv(csvFileName)
        except:
            print("Device_Sys_ID = {} get row data failure!".format(Device_Sys_ID))
