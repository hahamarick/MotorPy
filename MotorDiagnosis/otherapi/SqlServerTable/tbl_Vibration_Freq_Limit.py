import numpy as np
from SqlServerTable.SensorInformation import SensorInformationGet
TagColumnName = ["Device_Sys_ID", "Location", "Direction", "Freq", "Limit"]

# get sensor information
SensorInformationDict = SensorInformationGet()

# get Frequency and spectrum
Freq = np.array(range(0, 4097))
Spectrum = np.ones(4097)


# generator Vibration_Model_Tag table
LimitNumber = Freq.shape[0]
num_total = 0
for i in range(len(SensorInformationDict)):
    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        num_total += len(SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])

num_total *= LimitNumber
DeviceTagList = [['NULL'] * len(TagColumnName) for i in range(num_total)]

counter = 0
for i in range(len(SensorInformationDict)):
    DeviceSysID = SensorInformationDict[i]['Device_Sys_ID']
    for j in range(len(SensorInformationDict[i]['LocalInformation'])):
        LocalName = SensorInformationDict[i]['LocalInformation'][j]['LocalName']
        for k in range(len(SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'])):
            DirectName = SensorInformationDict[i]['LocalInformation'][j]['DirectInformation'][k]['DirectName']
            for freq, amp in zip(Freq, Spectrum):
                DeviceTagList[counter][TagColumnName.index('Device_Sys_ID')] = DeviceSysID
                DeviceTagList[counter][TagColumnName.index('Location')] = LocalName
                DeviceTagList[counter][TagColumnName.index('Direction')] = DirectName
                DeviceTagList[counter][TagColumnName.index('Freq')] = freq
                DeviceTagList[counter][TagColumnName.index('Limit')] = amp
                counter = counter + 1

# save Device_Tag
import pandas as pd
pd_data = pd.DataFrame(DeviceTagList, columns=TagColumnName)
pd_data.to_csv("tbl_Vibration_Freq_Limit.csv", index=False)




