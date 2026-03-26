#from .Logger import Logger
import numpy as np      
import pandas as pd
import datetime
from ..MotorDiagnosisImpl.vib_diagnostic import VibDiagnositc
from ..MSPC.Util import convertSQLTimeFormat, splitHbaseVectorAndRetainAllInfo
from ..MotorDiagnosisImpl.Util import Util
class AlarmEvent:
    sqltags = ['Category', 'Scale', 'BeginTime', 'MachineID', 'MachineName', 'Location', 'OperatePoint', 'AlarmPoint', 'Condition', 'PredictTime', 'TagNameList', "SendAlarm"]
    @staticmethod                 
    def __calDiagnosisValueAll(freqdata, accerlerator, category):
        signaltype = 1
        if category == "T2":
            signaltype = 3
        elif category == "SPE":
            signaltype = 2
        if isinstance(freqdata, str):    
            freqdata = splitHbaseVectorAndRetainAllInfo(freqdata)
        if freqdata is None:
            return ""
        else:
            return VibDiagnositc.calMSPCDisgnosticValue(freqdata, accerlerator, signaltype)

    #category is T2 or SPE or VRMS
    @staticmethod
    def calculateEvents2(currentdata, Modeldf, levels, accerlerator, ARModel, limitedCount, limitedvs ):   
        
        if (Modeldf is None or len(Modeldf) == 0):
            return (pd.DataFrame(), None)

        Modeldf.loc[:,'limitedvs'] = limitedvs
        Modeldf.loc[:,'levels'] = levels
        Modeldf.loc[Modeldf['levels'] > 0, 'accumlevelcount'] += 1
        Modeldf.loc[Modeldf['levels'] <= 0, 'accumlevelcount'] = 0

        freqdataorcontributions = Modeldf['freqdataorcontributions']
        AlarmedSpcSensordf = Modeldf.loc[Modeldf.accumlevelcount > limitedCount]
        if (len(AlarmedSpcSensordf) == 0):
            return (pd.DataFrame(), None)

        hbasresar = None
        sqlresar = None
        if freqdataorcontributions is None:
            freqdataorcontributions = [None] * len(AlarmedSpcSensordf.TagName)
        timestamp = convertSQLTimeFormat(currentdata.index[0])
        if (ARModel is not None):
            ARModel.setcalculateTags(list(AlarmedSpcSensordf.TagName))
            hbasresar,sqlresar = ARModel.predict(currentdata)
            pass

        SQLallres = []
        def __calculateEvent(data):
            SQLres = []
            tag = data.TagName
            category = data.category
            level = data.levels
            limit = data.Limit_AB if (data.category == 'VRMS' and data.limitedvs < 0) else data.limitedvs
            predlimitvalueupperbound = data.predlimitvalueupperbound
            freqdataorcontribution = data.freqdataorcontributions
            machineid = data.Device_Sys_ID
            nachinename = data.Caption
            location = data.Location
            ## Category
            if data.category == "VRMS":
                category = data.Parameter_Name
            SQLres.append(category)
            ## Scale
            SQLres.append(str(int(level)))
            ## BeginTime
            SQLres.append(timestamp)
            ## MachineID
            SQLres.append(machineid)
            ## MacnineName
            SQLres.append(nachinename)
            ## Location
            SQLres.append(location)
            ## OperatePoint
            try:
                value = np.around(np.float(currentdata[tag].values[0]), decimals=3)
                if (isinstance(value, np.ndarray)):
                    value = value[0]
            except Exception:
                # value = np.nan
                value = -1
            SQLres.append(value)
            ## AlarmPoint
            SQLres.append("{:.3f}".format(limit) + "," + "{:.3f}".format(predlimitvalueupperbound))
            ## Condition
            freqtag = freqdataorcontribution
            Condition = -1
            if data.category == "VRMS": #this is for SPC
                if (freqtag is not None):
                    if data.Parameter_Name in ['OA_Vel']:
                        Condition = AlarmEvent.__calDiagnosisValueAll(freqtag, accerlerator, category)
                    if data.Parameter_Name in ['Overall_Bearing']:
                        Condition = 99
            else:
                pass   #ignore mspc in current version
            SQLres.append(Condition)
            ## PredictTime
            if (hbasresar is not None):
                violatedtime = sqlresar[tag].values
                ## PredictTime
                SQLres.append(str(violatedtime[0]) if len(violatedtime) !=0 else "")
                try:
                    hbasetagoredcols = sqlresar[tag + "_predcol"].values[-1]
                except Exception:
                    hbasetagoredcols = ''
                ## TagNameList
                SQLres.append(hbasetagoredcols)
            else:
                ## PredictTime
                SQLres.append("")
                ## TagNameList
                SQLres.append("")
            ## SendAlarm
            try:
                if data.category == "VRMS":
                    SendAlarm = data.Vibration_SPC_Alarm
                else:
                    SendAlarm = data.SendAlarm

            except:
                SendAlarm = True
            SQLres.append(SendAlarm)
            return SQLres
            
        for (_,data) in AlarmedSpcSensordf.T.items():
            SQLallres.append(__calculateEvent(data))

        if len(SQLallres) == 0:
            SQLallres = [SQLallres]
        return hbasresar, pd.DataFrame(SQLallres, columns = AlarmEvent.sqltags).fillna('')     
        
    @staticmethod
    def getPredictionviolateTime(arpredictiondf, limit, currentTime):
        timstamps = [convertSQLTimeFormat(time) for time in list(arpredictiondf.index)]
        predictionvalue = arpredictiondf.values.reshape(-1)
        for i,pred in enumerate(predictionvalue):
            if pred > limit and datetime.datetime.strptime(timstamps[i], "%Y-%m-%d %H:%M:%S") > currentTime:
                break
        if i <= len(predictionvalue):
            return timstamps[i]
        else:
            return "19990701120000"   

    @staticmethod
    def calculateEventsHHT(SPCHHTModelRes, AlarmPoint=0, TestOutput=0):
        SQLallres = []
        SQLHHTres = None

        if SPCHHTModelRes is None:
            return SQLallres
        else:
            SPCHHTModelRes.rename({'Vibration_Spectrum_Alarm': 'SendAlarm'}, axis=1, inplace=True)

        for i in range(SPCHHTModelRes.shape[0]):
            if SPCHHTModelRes.iloc[i]['status'] >= AlarmPoint or TestOutput == 1:
                SQLallres.append(
                          ['Curve',                                         ## Category
                           '1',                                             ## Scale
                           convertSQLTimeFormat(SPCHHTModelRes.index[i]),   ## BeginTime
                           SPCHHTModelRes.iloc[i]['Device_Sys_ID'],         ## MachineID
                           SPCHHTModelRes.iloc[i]['Caption'],               ## MacnineName
                           SPCHHTModelRes.iloc[i]['Location'],              ## Location
                           SPCHHTModelRes.iloc[i]['status'],                ## OperatePoint
                           str(AlarmPoint),                                 ## AlarmPoint
                           '',                                              ## Conditon
                           '',                                              ## PredictTime
                           '',                                              ## TagNameList
                           SPCHHTModelRes.iloc[i]['SendAlarm']])            ## SendAlarm
        if SQLallres != []:
            SQLHHTres = pd.DataFrame(SQLallres, columns=AlarmEvent.sqltags).fillna('')
        return SQLHHTres