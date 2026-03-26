from MotorDiagnosis.MotorDiagnosisImpl.Configure import Configure
from MotorDiagnosis.MotorDiagnosisImpl import HBaseSource
from MotorDiagnosis.MotorDiagnosisImpl import SQLSource
import datetime
import numpy as np
import pandas as pd
import os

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


if __name__ == '__main__':
    ## parameters that get HBase data
    # timestamp = datetime.datetime(2019, 7, 25, 10, 30, 0)  # CPDC_TOUFEN
    timestamp = datetime.datetime(2019, 9, 12, 0, 0, 0)  # VM
    # timestamp = datetime.datetime.now()
    SamplingNumbers = int(1 * 144)
    SPCScaling = np.array([3, 5, 8])
    SQLFlag = True

    xmlFileName = r'C:\Users\970360\PycharmProjects\MotorPy/config.xml'
    config = Configure(xmlFileName)
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    ## get TagList from SQL
    tablename = 'tbl_Device_Tag'
    tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name', 'Limit_AB', 'Limit_BC', 'Limit_CD', 'Vibration_SPC']
    dfSQL = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)

    ## parse TagList
    Device_Sys_ID_TotalNumbers = pd.value_counts(dfSQL.Device_Sys_ID).keys().values.tolist()
    for Device_Sys_ID in Device_Sys_ID_TotalNumbers:
        tags = dfSQL[(dfSQL['Device_Sys_ID']==Device_Sys_ID) & (dfSQL['Vibration_SPC']==True)]['TagName'].values.tolist()
        for idx, tag in enumerate(tags):
            try:
                print("Get Device_Sys_ID = {}, Tag = {} rawdata".format(Device_Sys_ID, tag))
                dfHbase = hbasesource.getRangeDataFromHbase(tag, timestamp, float(config.samplingTime / 60), SamplingNumbers)
                if dfHbase is not None:
                    TimeStamps, TagVariableName, rawdata = __transformData(dfHbase[tag])
                    Mean = np.mean(rawdata)
                    Limit = np.std(rawdata)
                    LimitAB = np.around(Mean + SPCScaling[0] * Limit, decimals=2)
                    LimitBC = np.around(Mean + SPCScaling[1] * Limit, decimals=2)
                    LimitCD = np.around(Mean + SPCScaling[2] * Limit, decimals=2)

                    df = pd.DataFrame(np.hstack((rawdata.reshape(rawdata.shape[0], 1),
                              np.repeat(LimitAB, rawdata.shape[0]).reshape(rawdata.shape[0], 1),
                              np.repeat(LimitBC, rawdata.shape[0]).reshape(rawdata.shape[0], 1),
                              np.repeat(LimitCD, rawdata.shape[0]).reshape(rawdata.shape[0], 1))),
                              index=TimeStamps, columns=[tag, 'LimitAB', 'LimitBC', 'LimitCD'])

                    ## 儲存數據
                    if np.mean(rawdata) == 0:
                        csvFileName = os.path.join(r"../../data/SPCRawdata/", str(Device_Sys_ID) + '_' + tag + '_zero.csv')
                    else:
                        csvFileName = os.path.join(r"../../data/SPCRawdata/", str(Device_Sys_ID) + '_' + tag + '.csv')
                    df.to_csv(csvFileName)
                else:
                    print("Not get Device_Sys_ID = {}, Tag = {} DataLen = 0".format(Device_Sys_ID, tag))
                    LimitAB = 0
                    LimitBC = 0
                    LimitCD = 0

                ## wirte to SQL
                if SQLFlag:
                    tagValuePairsis = [[('Limit_AB', str(LimitAB))], [('Limit_BC', str(LimitBC))], [('Limit_CD', str(LimitCD))]]
                    whereStatementArray = ['TagName = \'{}\''.format(tag)] * 3
                    sqlsource.updateSQL(tagValuePairsis, whereStatementArray, tablename)

            except:
                print("Device_Sys_ID = {}, Tag = {} get SPC data failure!".format(Device_Sys_ID, tag))