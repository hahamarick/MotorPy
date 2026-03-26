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
            rawdata[i, ] = np.array(VariableList[i].split(',')[66:99])
    else:
        TagVariableName = TagName
        rawdata = np.zeros((VariableList.shape[0]), dtype=np.float32)
        for i in range(VariableList.shape[0]):
            timestamp = df.index[i]
            TimeStamps.append(timestamp.strftime('%Y-%m-%d %H:%M:00'))
            rawdata[i,] = np.array(VariableList[i])

    return TimeStamps, TagVariableName, rawdata


if __name__ == '__main__':
    TOUFENFlag = False

    if TOUFENFlag:
        timestamp = datetime.datetime.now()
        # timestamp = datetime.datetime(2019, 7, 25, 10, 30, 0)  # CPDC_TOUFEN
        SamplingNumbers = int(100 * 144)
        # Parameter_Name_list = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing', 'Feature_Spectrum']
        Parameter_Name_list = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing']
        xmlFileName = r'C:\Users\970360\PycharmProjects\MotorPy\config_toufen.xml'

    else:
        timestamp = datetime.datetime.now()
        # timestamp = datetime.datetime(2019, 5, 26, 12, 0, 0)  # DASHE
        SamplingNumbers = int(20 * 1440)
        Parameter_Name_list = ['Gap', 'Direct']
        xmlFileName = r'C:\Users\970360\PycharmProjects\MotorPy\config.xml'

    config = Configure(xmlFileName)
    hbasesource = HBaseSource.HbaseSource(config.hbase)
    sqlsource = SQLSource.SQLSource(config.sql)

    ## get TagList from SQL
    tablename = 'tbl_Device_Tag'
    tags = ['Device_Sys_ID', 'TagName', 'Parameter_Name', 'Vibration_SPC']
    dfs = sqlsource.getDataFrameFromSQL(tags, tablename, whereStatement=None)
    # dfs = pd.read_csv(r'C:\Users\970360\PycharmProjects\vibration_api\SqlServerTable\tbl_ITRI\tbl_Device_Tag.csv')  # csv test

    ## parse TagList
    Device_Sys_ID_TotalNumbers = pd.value_counts(dfs.Device_Sys_ID).keys().values.tolist()
    for Device_Sys_ID in Device_Sys_ID_TotalNumbers:
        if TOUFENFlag:
            MachineList = [9021, 9031, 9041, 9042, 9043, 9051, 9061, 9062, 9063, 9064, 9065, 9066, 9067, 9068, 9071, 9072, 9073, 9074]
        else:
            MachineList = [9033, 9034, 9035, 9036]

        if not(Device_Sys_ID in MachineList):
            continue

        print("GET DEVICE = {} DATA".format(Device_Sys_ID))
        try:
            dfAll = None
            for Parameter_Name in Parameter_Name_list:
                print("Get MachineID = {}, ParameterName = {} rawdata".format(Device_Sys_ID, Parameter_Name))
                tags = dfs[(dfs['Device_Sys_ID'] == Device_Sys_ID ) & (dfs['Vibration_SPC'] == True) & (dfs['Parameter_Name'] == Parameter_Name)]['TagName'].values.tolist()

                # df = hbasesource.getRangeDataFromHbase(tags, timestamp, float(config.samplingTime / 60), SamplingNumbers)
                df = pd.DataFrame()
                for tag in tags:
                    ret = hbasesource.getRangeDataFromHbase(tag, timestamp, float(config.samplingTime / 60), SamplingNumbers)
                    if ret is None:
                        print("TagName = {} IS NO DATA".format(tag))
                        continue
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
