from .Model import Model
from .ARPredModel import ARPredModel
from ..MSPC.LatentGoModelLoading import LatentGoModelLoading
from ..MSPC.MSPCFaultDiagnosis import MSPCFaultDiagnosis
from ..MotorDiagnosisImpl.AlarmEvent import AlarmEvent
from ..MotorDiagnosisImpl.Util import Util
import pandas as pd
import numpy as np
class MSPCModel(Model):
    def __getmodelidTag(self, tag):
        return self.LatentgoMSPC.hbaseoutputtags[tag]
    
    #TODO not used: Falult_Value, Falult_Classification, T2_AlarmPoint, SPE_AlarmPoint
    def __mspchbaseoutputtags(self):
        tags = ['T2_value','T2_limit','SPE','SPE_limit','Falult_Value','Falult_Classification',
         'T2_Contribution','SPE_Contribution','MSPC_Status','T2_Normal','SPE_Normal','ResidualStatus',
         'ResidualValue','ResidualLimit','ModelTypeID','Predictive','RealYValue','ModelID'
         ,'T2_AlarmPoint','SPE_AlarmPoint','Vrms_Status']  
        return [self.LatentgoMSPC.hbaseoutputtags[tag] for tag in tags]
     
    def __getT2SPEARinput(self):
        tags = ['T2_value','SPE']
        return [self.LatentgoMSPC.hbaseoutputtags[tag] for tag in tags]
    
    def __mspcsqloutputtags(self):
        return AlarmEvent.sqltags
            
    def __mspchbaseinputtags(self, no_lag_tags, hbasedatatags_vector):
        #return HBASE Tag (not model tag)
        tags = []
        for tag in no_lag_tags:
            index = tag.rfind('_')
            if index != -1 and tag[-1] == 'X' and tag[:index] in hbasedatatags_vector:
                tags.append(tag[:index]) 
            else:
                tags.append(tag)                
        return list(set(tags))
        #return ["GTECH.%s.A1.H.Auto_Spectrum" % self.modelid]

    def __init__(self, LatentgoMSPC, configure, hbasedatatags_vector, hbasesource, SensorDeviceNamedf):
        def __get__tags__with_lag(tagnamewithlag):
            if tagnamewithlag is None:
                return None,0,0,[]
            #caculate max lag
            orilag = -1
            uniquelags = []
            res = []
            for (tag,lag,_) in tagnamewithlag:
                if lag != orilag:
                    orilag = lag  
                    if (len(res) > 0):
                        uniquelags.extend(res[-1])            
                    res.append([])
                res[-1].append(tag)
            uniquelags.extend(res[-1])
            return res,len(res)-1,len(tagnamewithlag),list(set(uniquelags))
        
        self.configure = configure
        self.oridata = None
        self.modelid = str(LatentgoMSPC.id)
        self.hbasesource = hbasesource
        self.__all_tagsx, self.__maxlagx,self.__all_tags_sziex,self._no_lag_tagsx = __get__tags__with_lag(LatentgoMSPC.analysis.tagNamesX)
        self.__all_tagsy, self.__maxlagy,self.__all_tags_sziey,self._no_lag_tagsy = __get__tags__with_lag(LatentgoMSPC.analysis.tagNamesY)

        self.__maxlag = max(self.__maxlagx,self.__maxlagy)
        self.__all_tags_szie = self.__all_tags_sziex + self.__all_tags_sziey
        self.__no_lag_tags = self._no_lag_tagsx + self._no_lag_tagsy
        

        self.LatentgoMSPC = LatentgoMSPC
        self.t2limit = np.array([x* LatentgoMSPC.T2Scaling for x in LatentgoMSPC.analysis.t2limit])
        self.spelimit = np.array([x* LatentgoMSPC.SPEScaling for x in LatentgoMSPC.analysis.SPElimit])
        limitvalueforar = np.array([MSPCFaultDiagnosis.getMSPCARLimitValue(LatentgoMSPC.alarmLimit, self.t2limit, True)\
            ,MSPCFaultDiagnosis.getMSPCARLimitValue(LatentgoMSPC.alarmLimit, self.spelimit, False)])

        inputhbasetags = self.__mspchbaseinputtags(self.__no_lag_tags, hbasedatatags_vector)
        outputhbasetags = self.__mspchbaseoutputtags()
        outputsqltags = self.__mspcsqloutputtags()
        super(MSPCModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags, self.__maxlag + 1)
        
        self.limitedCount = self.configure.mspclimitcount
        self.accerlerator = 1
        
        MSPCdf = pd.DataFrame([["T2"],["SPE"]],columns=['category'])
        MSPCdf['Location'] = np.ones(len(MSPCdf['category']))
        MSPCdf['Device_Sys_ID'] = np.array([self.modelid, self.modelid])
        MSPCdf['accumlevelcount'] = np.zeros(len(MSPCdf['category']))
        MSPCdf['TagName'] = self.__getT2SPEARinput()
        MSPCdf['limitedvs'] = limitvalueforar
        MSPCdf['predlimitvalueupperbound'] = self.configure.arconfig['defaultAlarmForMSPCFactor'] * MSPCdf['limitedvs']
        MSPCdf['Caption'] = np.repeat(SensorDeviceNamedf[SensorDeviceNamedf['Device_Sys_ID'] == int(self.modelid)]['Caption'].values, 2)
        MSPCdf['SendAlarm'] = np.repeat(LatentgoMSPC.SendAlarm, 2)

        self.MSPCdf = MSPCdf
        self.ARModel = ARPredModel(list(MSPCdf['TagName']), self.configure,
            dict(zip(self.MSPCdf.TagName, self.MSPCdf.predlimitvalueupperbound)), self.hbasesource)     
    
    #returned tag is hbase tag (without freq expansion)
    def getUsedHbaseInputTags(self):
        return self.inputhbasetags
    
    def getModelID(self):
        return self.modelid
  
    def __get_data_withlag(self, data, lagtags):
        if lagtags is None:
            return None
        alldata = []
        for i,tagsforlagi in enumerate(lagtags):
            values = data[tagsforlagi].values
            if len(values) >= i+1:
                alldata.append(values[-(i+1),:])
            else:
                alldata.append(np.array([np.nan] * len(tagsforlagi)))
        return np.hstack(alldata) 
        
    def __getandupdatedata(self, data): 
        newdata = pd.DataFrame(np.array([[np.nan]*len(self.__no_lag_tags)]), columns = self.__no_lag_tags ,index = data.index)
        try:          
            newdata = data[self.__no_lag_tags]
        except Exception:
            missingtag = set.difference(set(self.__no_lag_tags),set(list(data.columns)))
            self.logger.warn("data has not found in hbase " + str(missingtag))
            pass   
        return super(MSPCModel, self).persistentdata(newdata)
                          
                          
    def __getMSPCInputData(self, hbasedata):
        #add lag and update stored data 
        oridata = self.__getandupdatedata(hbasedata)

        #get used data for current time from oridata (include lag)
        current_data_expand_lagsx = self.__get_data_withlag(oridata, self.__all_tagsx)
        if (current_data_expand_lagsx is not None):
            current_data_expand_lagsx = current_data_expand_lagsx.reshape(1,-1)
        current_data_expand_lagsy = self.__get_data_withlag(oridata, self.__all_tagsy)
        if (current_data_expand_lagsy is not None):
            current_data_expand_lagsy = current_data_expand_lagsy.reshape(1,-1)
        return (current_data_expand_lagsx, current_data_expand_lagsy,hbasedata.index)

    def __calculateMSPC(self, current_data_expand_lags):
        current_data_expand_lagsx, current_data_expand_lagsy, timeindex = current_data_expand_lags[0], current_data_expand_lags[1],current_data_expand_lags[2]
        mspcres = LatentGoModelLoading.calculatePCAPLS(current_data_expand_lagsx, current_data_expand_lagsy,\
            self.modelid,self.LatentgoMSPC)
        HbaseMSPCres = pd.DataFrame(np.array([np.nan] * len(self.outputhbasetags)).reshape(1,-1),\
            columns = self.outputhbasetags, index = timeindex).astype(object)
        if mspcres is not None:
            mspcres.columns = [self.__getmodelidTag(col) for col in mspcres.columns]
            resvstr = mspcres.applymap(Util.convert1DNumpyIfNotDoubleToStr)
            HbaseMSPCres.loc[:,mspcres.columns] = resvstr.values
        return (HbaseMSPCres, mspcres)       
                          
    def __checkAlarmAndGetEvent(self, MSPCres):
        HbaseMSPCres, mspcres = MSPCres[0], MSPCres[1]
        SQLres = None
        if (mspcres is not None):
            levels = mspcres[['%s.MSPC_Status' %str(self.modelid),'%s.MSPC_Status' %str(self.modelid)]].values.reshape(-1)#MSPC_Status
            limitedvs = self.MSPCdf['limitedvs'].values
            #TODO test mspc get alarm
            if self.configure.TestOutput == 1:
                levels = np.array([1,1.])

            self.limitedCount = 0
            contributions = np.array(mspcres[['%s.T2_Contribution' %str(self.modelid), '%s.SPE_Contribution' %str(self.modelid)]].values.reshape(-1))
            
            self.MSPCdf['freqdataorcontributions'] = contributions
            HbaseAlarmARRes, SQLres = AlarmEvent.calculateEvents2(HbaseMSPCres, self.MSPCdf, levels, self.accerlerator, self.ARModel, self.limitedCount, limitedvs)
            Hbaseres = pd.concat([HbaseMSPCres, HbaseAlarmARRes], axis=1)
            if SQLres is not None:
                SQLres = SQLres.iloc[[0]]
        return Hbaseres, SQLres
    
    def predict(self,hbasedata):
        super(MSPCModel, self).predict(hbasedata)
        if (self.hasEvaluated()):
            return (None,None, None)
        
        current_data_expand_lags = self.__getMSPCInputData(hbasedata)
        MSPCres = self.__calculateMSPC(current_data_expand_lags)
        (Hbaseres, SQLres) = self.__checkAlarmAndGetEvent(MSPCres)
        return Hbaseres, SQLres, None