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
    TagVariableName = []
    TimeStamps = []
    rawdata = np.zeros((VariableList.shape[0], 33), dtype=np.float32)
    for i in range(VariableList.shape[0]):
        if i == 0:
            for k in range(int(len(VariableList[i].split(',')) / 3)):
                TagVariableName.append(TagName + '_' + np.str(np.float(VariableList[i].split(',')[k])) + 'X')

        timestamp = df.index[i]
        TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
        rawdata[i, ] = np.array(VariableList[i].split(',')[66:99])

    return TimeStamps, TagVariableName, rawdata

if __name__ == '__main__':
    config = Configure(xmlFileName=r'config_hbase.xml')
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    ## get TagList from SQL
    tablename = 'tbl_Device_Tag'
    tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name']
    dfs = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)
    # dfs = pd.read_csv(r'C:\Users\970360\PycharmProjects\vibration_api\SqlServerTable\tbl_ITRI\tbl_Device_Tag.csv')  # csv test

    ## parse TagList
    Device_Sys_ID_TotalNumbers = pd.value_counts(dfs.Device_Sys_ID).keys().values.tolist()
    for Device_Sys_ID in Device_Sys_ID_TotalNumbers:
        Parameter_Name = 'Feature_Spectrum'
        tags = dfs[(dfs['Device_Sys_ID'] == Device_Sys_ID) & (dfs['Parameter_Name'] == Parameter_Name)]['TagName'].values.tolist()

        ## get HBase data
        timestamp = datetime.datetime(2019, 5, 9, 17, 0, 0)
        timestamp = datetime.datetime(2019, 1, 21, 0, 0, 0)  # CPDC_TOUFEN
        SamplingNumbers = 500
        df = hbasesource.getRangeDataFromHbase(tags, timestamp, float(config.samplingTime / 60), SamplingNumbers)

        DataSet = []
        TagVariableNameSet = []
        TimeStamps = []
        for idx in range(len(tags)):
            TimeStamps, TagVariableName, rawdata = __transformData(df[tags[idx]])
            if idx == 0:
                TagVariableNameSet = TagVariableName
                DataSet = rawdata
            else:
                TagVariableNameSet = np.hstack((TagVariableNameSet, TagVariableName))
                DataSet = np.hstack((DataSet, rawdata))

        ## 儲存數據
        csvFileName = os.path.join(r"../../data", str(Device_Sys_ID) + '.csv')
        df = pd.DataFrame(DataSet, index=TimeStamps, columns=TagVariableNameSet)
        df.to_csv(csvFileName)
