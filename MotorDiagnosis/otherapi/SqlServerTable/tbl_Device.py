from SqlServerTable.SensorInformation import SensorInformationGet
TagColumnName = ["Sys_ID","Active","DeviceName","Caption","Location","Longitude","Latitude","Real","Com","Station_ID","Status","Description","OEE","OEE_Output_Tag","Output_Target","OEE_QUA_Tag","OEE_QUA_Target","OEE_QUA_df","OEE_Status_Tag","OEE_Status_Threshold","SeriesNumber","RPM","Power","HP","RatedVoltage","GraphID","AlarmLevel","Vibration_MSPC_ID"]

# get sensor information
SensorInformationDict = SensorInformationGet()

# generator Vibration_Model_Tag table
num_total = len(SensorInformationDict)
DeviceList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

counter = 0
for i in range(len(SensorInformationDict)):
    DeviceList[counter][TagColumnName.index('Sys_ID')] = SensorInformationDict[i]['Device_Sys_ID']
    DeviceList[counter][TagColumnName.index('Active')] = '1'
    DeviceList[counter][TagColumnName.index('DeviceName')] = 'Machine'
    DeviceList[counter][TagColumnName.index('Caption')] = SensorInformationDict[i]['AreaName'] + '_' + SensorInformationDict[i]['MachineName']
    DeviceList[counter][TagColumnName.index('Real')] = '1'
    DeviceList[counter][TagColumnName.index('Status')] = '1'
    DeviceList[counter][TagColumnName.index('Vibration_MSPC_ID')] = SensorInformationDict[i]['Device_Sys_ID']
    counter += 1

# save tbl_Vibration_Model_Tag
import pandas as pd
pd_data = pd.DataFrame(DeviceList, columns=TagColumnName)
pd_data.to_csv("tbl_Device.csv", index=False)

