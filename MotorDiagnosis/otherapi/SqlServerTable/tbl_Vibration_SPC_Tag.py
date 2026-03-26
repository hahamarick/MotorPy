from SqlServerTable.SensorInformation import SensorInformationGet
TagColumnName = ["Device_Sys_ID", "Location", "Direction", "Parameter_Name", "TagName"]
ParameterNameList = ['OA_Acc', 'OA_Vel', 'OA_Disp', 'Crest_Factor', 'Overall_Bearing', 'Auto_Spectrum']

# get sensor information
SensorInformationDict = SensorInformationGet()

# generator Vibration_Model_Tag table
num_total = 0
for i in range(len(SensorInformationDict)):
    # add Location.ALL.Status numbers
    if True: #'Auto_Spectrum' in ParameterNameList:
        num_total += len(SensorInformationDict[i]['LocalInformation']) * (len(ParameterNameList) - 1)
    else:
        num_total += len(SensorInformationDict[i]['LocalInformation']) * len(ParameterNameList)

    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        num_total += len(SensorInformationDict[i]['LocalInformation'][j]['DirectInformation']) * len(ParameterNameList)

DeviceTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

counter = 0
for i in range(len(SensorInformationDict)):
    DeviceSysID = SensorInformationDict[i]['Device_Sys_ID']
    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        LocalName = SensorInformationDict[i]['LocalInformation'][j]['LocalName']
        for k in range(len(SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])):
            DirectName = SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['DirectName']
            for l in range(len(ParameterNameList)):
                ParameterName = ParameterNameList[l]
                TagName = DeviceSysID + '.' + LocalName + '.' + DirectName + '.' + ParameterName + '.' + 'Status'
                DeviceTagList[counter][TagColumnName.index('Device_Sys_ID')] = DeviceSysID
                DeviceTagList[counter][TagColumnName.index('Location')] = LocalName
                DeviceTagList[counter][TagColumnName.index('Direction')] = DirectName
                DeviceTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterName
                DeviceTagList[counter][TagColumnName.index('TagName')] = TagName
                counter += 1

RemoveTag = 'Auto_Spectrum'
ParameterNameList.remove(RemoveTag)
for i in range(len(SensorInformationDict)):
    DeviceSysID = SensorInformationDict[i]['Device_Sys_ID']
    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        LocalName = SensorInformationDict[i]['LocalInformation'][j]['LocalName']
        DirectName = 'ALL'
        for l in range(len(ParameterNameList)):
            ParameterName = ParameterNameList[l]
            TagName = DeviceSysID + '.' + LocalName + '.' + DirectName + '.' + ParameterName + '.' + 'Status'
            DeviceTagList[counter][TagColumnName.index('Device_Sys_ID')] = DeviceSysID
            DeviceTagList[counter][TagColumnName.index('Location')] = LocalName
            DeviceTagList[counter][TagColumnName.index('Direction')] = DirectName
            DeviceTagList[counter][TagColumnName.index('Parameter_Name')] = ParameterName
            DeviceTagList[counter][TagColumnName.index('TagName')] = TagName
            counter += 1

# save Device_Tag
import pandas as pd
pd_data = pd.DataFrame(DeviceTagList, columns=TagColumnName)
pd_data.to_csv("tbl_Vibration_SPC_Tag.csv", index=False)




