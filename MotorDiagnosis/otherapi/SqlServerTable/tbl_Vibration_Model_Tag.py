from SqlServerTable.SensorInformation import SensorInformationGet
TagColumnName = ['Table_ID', 'Model_ID', 'Active', 'TagName', 'Parameter_Name', 'Caption', 'DataType', 'CalType', 'Unit', 'Description']

ParameterNameList = ['T2_value', 'T2_limit', 'SPE', 'SPE_limit' ,'Falult_Value', 'Falult_Classification', 'T2_Contribution', 'SPE_Contribution', 'MSPC_Status',
                'T2_Normal', 'SPE_Normal', 'ResidualStatus', 'ResidualValue', 'ResidualLimit', 'ModelTypeID', 'Predictive', 'RealYValue', 'ModelID',
                'T2_AlarmPoint', 'SPE_AlarmPoint', 'Vrms_Status']

# get sensor information
SensorInformationDict = SensorInformationGet()

# generator Vibration_Model_Tag table
num_total = len(SensorInformationDict) * len(ParameterNameList)
VibrationModelTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

counter = 0
for i in range(len(SensorInformationDict)):
    for j in range(len(ParameterNameList)):
        VibrationModelTagList[counter][TagColumnName.index('Table_ID')] = str(counter + 1)
        VibrationModelTagList[counter][TagColumnName.index('Model_ID')] = SensorInformationDict[i]['Device_Sys_ID']
        VibrationModelTagList[counter][TagColumnName.index('Active')] = '1'
        VibrationModelTagList[counter][TagColumnName.index('TagName')] = SensorInformationDict[i]['Device_Sys_ID'] + '.' + ParameterNameList[j]
        VibrationModelTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterNameList[j]
        VibrationModelTagList[counter][TagColumnName.index('Caption')] = ParameterNameList[j]
        if ParameterNameList[j] in ['T2_limit', 'SPE_limit', 'T2_Contribution', 'SPE_Contribution', 'ResidualStatus', 'ResidualValue', 'ResidualLimit','Predictive	RealYValue']:
            VibrationModelTagList[counter][TagColumnName.index('DataType')] = 'Vector'
        else:
            VibrationModelTagList[counter][TagColumnName.index('DataType')] = 'Float'
        VibrationModelTagList[counter][TagColumnName.index('CalType')] = 'MSPC'
        counter += 1

# save tbl_Vibration_Model_Tag
import pandas as pd
pd_data = pd.DataFrame(VibrationModelTagList, columns=TagColumnName)
pd_data.to_csv("tbl_Vibration_Model_Tag.csv", index=False)
