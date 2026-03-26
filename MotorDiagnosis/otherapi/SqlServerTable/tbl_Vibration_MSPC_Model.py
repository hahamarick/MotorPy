from SqlServerTable.SensorInformation import SensorInformationGet
TagColumnName = ['ModelID', 'VersionNum', 'ModelName', 'ModelFileName', 'UploadFileName', 'T2Scale', 'SPEScale',
                 'Description', 'Comment', 'Alias', 'GroupIndex', 'GroupName', 'SamplingTime', 'UploadTime', 'VariableX', 'VariableY',
                 'RunningResult', 'State', 'StatusDesc', 'USerID']

# get sensor information
SensorInformationDict = SensorInformationGet()

# generator Device_Tag for table
num_total = len(SensorInformationDict)
VibrationMSPCModelTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

counter = 0
for i in range(len(SensorInformationDict)):
    VibrationMSPCModelTagList[counter][TagColumnName.index('ModelID')] = SensorInformationDict[i]['Device_Sys_ID']
    VibrationMSPCModelTagList[counter][TagColumnName.index('VersionNum')] = 1
    counter += 1

# save Vibration_MSPC_Model
import pandas as pd
pd_data = pd.DataFrame(VibrationMSPCModelTagList, columns=TagColumnName)
pd_data.to_csv("tbl_Vibration_MSPC_Model.csv", index=False)
