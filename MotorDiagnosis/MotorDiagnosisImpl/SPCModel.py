from ..MSPC import Logger
from .Model import Model
from .MSPCSensorModel import MSPCSensorModel
from .SPCLocationModel import SPCLocationModel
from .ARPredModel import ARPredModel
from .SPCHHTModel import SPCHHTModel
import pandas as pd
import numpy as np
from ..MSPC.Util import mergeDataFrame, checkNaNHbaseOutputTagName
from ..MotorDiagnosisImpl.AlarmEvent import AlarmEvent

class SPCModel(Model):
    def __getMSPCSensorModel(self, mspcmodels):
        models = []
        for mspcmodel in mspcmodels:
            modelid = mspcmodel.getModelID()
            tags = []
            usedtags = mspcmodel.getUsedHbaseInputTags()
            for tag in usedtags:
                try:
                    tags.append(self.spectrumtosensormapping[tag])
                except Exception:
                    #TODO: add mspc feature spectrum
                    # self.Logger.error("some sensors used in MSPC Model %s has not found" % str(modelid))
                    continue
            models.append(MSPCSensorModel(tags, modelid))
        return models  
    
    def __sqloutputtags(self):
        return AlarmEvent.sqltags
    
    
    def __init__(self, Sensordf, SensorHbaseOutputTagNamesdf, hhtlimitsdf, configure, mspcmodels, hbasesource):
        self.__hbasesource = hbasesource
        self.configure = configure
        self.Logger = Logger.Logger.logger
        
        
        SensorHbaseOutputTagNamesdf.rename({'TagName':'HbaseOutputTagName'}, axis=1, inplace=True)
        
        sensortofeaturespectrum = Sensordf[['TagName', 'Parameter_Name', 'Location', 'Direction', 'Device_Sys_ID']].groupby(['Location', 'Direction', 'Device_Sys_ID'])\
            .apply(lambda x: x.loc[x.Parameter_Name=='Feature_Spectrum']).reset_index(drop=True).rename({'TagName':'Feature_SpectrumName'}, axis=1)
        sensortoautospectrum = Sensordf[['TagName','Parameter_Name', 'Location', 'Direction', 'Device_Sys_ID']].groupby(['Location', 'Direction', 'Device_Sys_ID'])\
            .apply(lambda x: x.loc[x.Parameter_Name=='Auto_Spectrum']).reset_index(drop=True).rename({'TagName':'Auto_SpectrumName'}, axis=1)

        Sensordf = pd.merge(Sensordf, sensortofeaturespectrum[['Feature_SpectrumName', 'Location', 'Direction', 'Device_Sys_ID']],\
            on =['Location', 'Direction', 'Device_Sys_ID'], how='left')
        Sensordf = pd.merge(Sensordf, sensortoautospectrum[['Auto_SpectrumName', 'Location', 'Direction', 'Device_Sys_ID']],\
            on =['Location', 'Direction', 'Device_Sys_ID'], how='left')

        # self.HHTcalculatedTag = list(Sensordf[Sensordf['Vibration_Spectrum']==True]['TagName'])
        self.HHTcalculatedTagdf = Sensordf[Sensordf['Vibration_Spectrum']==True][['TagName', 'Parameter_Name', 'Device_Sys_ID', 'Caption', 'Location', 'Direction', "Vibration_Spectrum_Alarm"]]

        SPCSensorsdf = pd.merge(Sensordf[Sensordf['Vibration_SPC']==True], SensorHbaseOutputTagNamesdf, on=["Location", "Direction", "Device_Sys_ID", "Parameter_Name"], how='left')
        SPCSensorsdf['Limit_V'] = -1                  
        SPCSensorsdf['accumlevelcount'] = 0
        SPCSensorsdf['category'] = 'VRMS'
        SPCSensorsdf['predlimitvalueupperbound'] = SPCSensorsdf.Limit_CD# * self.configure.arconfig['defaultAlarmForMSPCFactor']
        self.SPCSensorsdf = SPCSensorsdf
        inputhbasetags = list(SPCSensorsdf['TagName']) #hbase tags for input data of this model 
        outputhbasetags = list(SPCSensorsdf['HbaseOutputTagName'])
        SPCSensorsdf = checkNaNHbaseOutputTagName(SPCSensorsdf, self.Logger)
        self.accerlerator = 0
        self.ARModel = ARPredModel(inputhbasetags, self.configure, \
            dict(zip(self.SPCSensorsdf.TagName, self.SPCSensorsdf.Limit_CD)), self.__hbasesource)    

        outputsqltags = self.__sqloutputtags()#SQL column name for model result 
        super(SPCModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags)
        
        #initialize other calculated Model
        self.MSPCSensorModel = self.__getMSPCSensorModel(mspcmodels)
        self.SPCLocationModel = SPCLocationModel(Sensordf, SensorHbaseOutputTagNamesdf) 
        self.SPCHHTModel = SPCHHTModel(Sensordf, SensorHbaseOutputTagNamesdf, hhtlimitsdf) 

    def __filterHBaseInputData(self, hbasedata):
        data = pd.DataFrame(np.array([np.nan] * len(self.inputhbasetags)).reshape(1,-1), columns = \
            self.inputhbasetags, index = hbasedata.index)
        existedcol = set.intersection(set(self.inputhbasetags), set(hbasedata.columns))  
        nonexistedcol = set(self.inputhbasetags) - set(existedcol)
        if (len(nonexistedcol)):
            self.logger.warn("data has not found in hbase %s", str(nonexistedcol) )
        data.loc[:,existedcol] = hbasedata.loc[:,existedcol]
        return data

    def __calculateSPCLevel(self, data, timestamp):
        def caluclateState(diff):
            if np.any(np.isnan(diff)):
                return -1
            try:
                status = len(diff)
                for i,v in enumerate(diff):
                    if v <= 0:
                        status = i
                        break 
                return status#A:0 B:1 C:2 D:3
            except Exception:
                return -1
 
        #TODO test events
        if self.configure.TestOutput == 1:
            self.limitedCount = -1

        else:
            self.limitedCount = 0

        limitabcd = self.SPCSensorsdf[['Limit_AB','Limit_BC','Limit_CD']].values
        levels = np.array([caluclateState(diff) for diff in data.values.T - limitabcd]).T 
        HbaseSPCStatusres = pd.DataFrame(levels.reshape(1,-1), columns = self.outputhbasetags, index = timestamp)  
        return (HbaseSPCStatusres,levels)
    
    def __calculateVibrationSpectrum(self, timestamp):
        # autodata = self.__hbasesource.getDataFromHbase(list(self.HHTcalculatedTag), timestamp[0])
        # autodata = self.__hbasesource.getRecentDataFromHbase(list(self.HHTcalculatedTag), timestamp[0], self.configure.samplingTimeMin)
        autodata = self.__hbasesource.getRecentDataFromHbase(list(self.HHTcalculatedTagdf['TagName']), timestamp[0], self.configure.samplingTimeMin*2)
        SPCHHTModelRes = self.SPCHHTModel.predict(autodata, self.HHTcalculatedTagdf)
        return SPCHHTModelRes

    def __checkAlarmAndGetEvent(self, levels, spcdata, timestamp):
        if spcdata.empty:
            return(None, None)

        def __getSpectrumData(spectrumtags):
            freqdata = pd.DataFrame([[None] * len(spectrumtags)], columns = spectrumtags, index = timestamp)
            hbasefreqdata = self.__hbasesource.getRecentDataFromHbase(spectrumtags, timestamp[0], self.configure.samplingTimeMin * 2)
            # freqdata[hbasefreqdata.columns] = hbasefreqdata
            for idx, tag in enumerate(freqdata.columns):
                try:
                    freqdata.T.iloc[idx] = hbasefreqdata[tag][0]
                except:
                    freqdata.T.iloc[idx] = None
                    self.Logger.logger.warning("GET FEATURE SPECTRUM : {} FAILURE!".format(tag))
            return freqdata
        sepcfeaturenames = list(self.SPCSensorsdf.loc[self.SPCSensorsdf['TagName'].isin(self.SPCSensorsdf.TagName)]['Feature_SpectrumName'].values)
        self.SPCSensorsdf['freqdataorcontributions'] = __getSpectrumData(sepcfeaturenames).values[0,:]
        limitabcd_v = self.SPCSensorsdf[['Limit_V','Limit_AB','Limit_BC','Limit_CD']].values
        HbaseAlarmARRes, SQLres = AlarmEvent.calculateEvents2(spcdata, self.SPCSensorsdf, levels, self.accerlerator, self.ARModel,
            self.limitedCount, limitabcd_v[np.arange(0,len(levels)), levels])
        return (HbaseAlarmARRes, SQLres)

    def __calculateSPCLocationRes(self, levels, timestamp):
        StatusRes = pd.DataFrame(levels.reshape(1,-1), columns = self.inputhbasetags, index = timestamp)
        SPCLocationRes = self.SPCLocationModel.predict(StatusRes)[0]
        return SPCLocationRes

    def __checkAlarmAndGetEventHHT(self, SPCHHTModelRes):
        HbaseAlarmARResHHT = None
        SQLHHTres = AlarmEvent.calculateEventsHHT(SPCHHTModelRes, self.configure.spectrumalarmcount, self.configure.TestOutput)
        return HbaseAlarmARResHHT, SQLHHTres

    def __calculateMSPCSensorsRes(self, levels, timestamp):
        StatusRes = pd.DataFrame(levels.reshape(1,-1), columns = self.inputhbasetags, index = timestamp)
        MSPCSensorStatusRes = []  
        #TODO
        for model in self.MSPCSensorModel:
            MSPCSensorStatusRes.append(model.predict(StatusRes)[0])
        return mergeDataFrame(MSPCSensorStatusRes)

    def predict(self,hbasedata):  
        super(SPCModel, self).predict(hbasedata)
        timestamp = hbasedata.index 
        #check if timestamp is newer than last timestamp
        if (self.hasEvaluated()):
            return (None,None)  
        
        #if data col is not in hbasedata set it as nan
        spcdata = self.__filterHBaseInputData(hbasedata)

        ## calculate SPC Model
        (HbaseSPCStatusres, levels) = self.__calculateSPCLevel(spcdata, timestamp)
        HbaseAlarmARRes, SQLSPCres = self.__checkAlarmAndGetEvent(levels, spcdata, timestamp)

        ## calculate HHTModel
        # TODO:SPCHHTModelRes function need to test
        SPCHHTModelRes = self.__calculateVibrationSpectrum(timestamp)
        HbaseAlarmARResHHT, SQLHHTres = self.__checkAlarmAndGetEventHHT(SPCHHTModelRes)

        ## calculate MSPC Model
        MSPCSensorStatusRes = self.__calculateMSPCSensorsRes(levels, timestamp)

        ## calculate SPC Location
        SPCLocationRes = self.__calculateSPCLocationRes(levels, timestamp)
        
        ## merge all hbase result
        Hbaseres = mergeDataFrame([HbaseSPCStatusres, HbaseAlarmARRes, SPCLocationRes, MSPCSensorStatusRes])
        ## merge all sql result
        if SQLHHTres is None or len(SQLHHTres) == 0:
            SQLres = SQLSPCres
        else:
            SQLres = mergeDataFrame([SQLSPCres, SQLHHTres], axis=0)
        return Hbaseres, SQLres, SPCLocationRes