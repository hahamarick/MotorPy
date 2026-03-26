from .Model import Model
from ..MSPC import Logger
from ..MSPC.Util import checkNaNHbaseOutputTagName
import pandas as pd
import numpy as np


class SPCHHTModel(Model):
    def __init__(self, Sensordf, SensorHbaseOutputTagNamesdf, hhtlimitsdf):  
        self.Logger = Logger.Logger.logger
        hhtlimitsdf = hhtlimitsdf.groupby(["Device_Sys_ID","Location","Direction"]).apply(\
            lambda x: pd.DataFrame([[x.sort_values("Freq")['Limit'].values]],columns=['Limits'])).reset_index()

        hhtlimitsdf = pd.merge(Sensordf[Sensordf['Vibration_Spectrum']==True], hhtlimitsdf,\
            on =["Location","Device_Sys_ID","Direction"],how='left')
        hhtlimitsdf = pd.merge(hhtlimitsdf, SensorHbaseOutputTagNamesdf,\
            on =["Location","Device_Sys_ID","Direction","Parameter_Name"],how='left')
        
        hhtlimitsdf = checkNaNHbaseOutputTagName(hhtlimitsdf, self.Logger)
        inputhbasetags = list(hhtlimitsdf['TagName'])
        self.hhtlimitsmap = list(hhtlimitsdf['Limits'])
        outputhbasetags = list(hhtlimitsdf['HbaseOutputTagName'])
        outputsqltags = []
        super(SPCHHTModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags)
 
    def predict(self, currentdata, HHTdatadf):
        super(SPCHHTModel, self).predict(currentdata)
        if (self.hasEvaluated()):
            # return (None,None)
            return None

        timestamp = currentdata.index
        currentdatatags = list(currentdata.keys().values)
        resAlldf = None
        for inputhbasetag, limit in zip(self.inputhbasetags, self.hhtlimitsmap):
            status = -1
            try:
                if inputhbasetag in currentdatatags:
                    hbasedata = currentdata[inputhbasetag].values[-1]
                    freqdata = np.array([np.float64(v) for v in hbasedata.split(',')]).reshape(-1)
                    if isinstance(limit, float):
                        self.Logger.logger.warning("HHT STATUS CALCULATION FAILURE!, TAG = {} LIMIT = {}".format(inputhbasetag, limit))
                    else:
                        status = len(np.where(freqdata > limit)[0])
                else:
                    self.Logger.logger.warning("HHT STATUS CALCULATION FAILURE!, TAG = {} IS NO DATA".format(inputhbasetag))
            except Exception:
                # print("HHT STATUS CALCULATION FAILURE!, TAG = {}".format(inputhbasetag))
                # self.Logger.logger.warning("HHT STATUS CALCULATION FAILURE!, TAG = {}".format(inputhbasetag))
                self.Logger.logger.warning("HHT STATUS CALCULATION FAILURE!, TAG = {}, DataLen = {}, LIMITLen = {}".
                                           format(inputhbasetag, freqdata.shape, self.hhtlimitsmap[self.inputhbasetags.index(inputhbasetag)].shape))
                status = -1

            # allstatus.append(status)
            resdf = pd.merge(HHTdatadf[HHTdatadf['TagName'] == inputhbasetag].set_index(timestamp), pd.DataFrame(status, columns=['status'], index=timestamp),
                     left_index=True, right_index=True)
            if resAlldf is None:
                resAlldf = resdf
            else:
                resAlldf = pd.concat([resAlldf, resdf], axis=0)
        # return pd.DataFrame(np.array([allstatus]).reshape(1,-1), columns = self.outputhbasetags, index = timestamp)
        return resAlldf