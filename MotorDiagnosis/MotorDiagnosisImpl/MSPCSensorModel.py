from .Model import Model
import pandas as pd
import numpy as np

class MSPCSensorModel(Model):
    
    def __mspchbaseinputtagsAndSensorInfo(self):
        #tag[0] is list of tagnames for [Acc,Vel,Disp]
        #1 is for OA_Val
        return {tag[0][1]:tag[1] for tag in self.tags}
        
    #tags: list of tuple ([Hbase Tag Name for Acc,Vel,Disp], "deviceid,location,direction")
    def __init__(self, tags, modelsid):
        self.tags = tags
        self.modelsid = modelsid
        sensorsdir = self.__mspchbaseinputtagsAndSensorInfo()
        
        inputhbasetags = list(sensorsdir.keys())
        self.sensorinfodir = sensorsdir
        
        outputhbasetags = ['Vrms_Status']
        outputsqltags = []
        super(MSPCSensorModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags)
        
        
    def predict(self,currentdata):
        super(MSPCSensorModel, self).predict(currentdata)
        if (self.hasEvaluated()):
            return (None,None)
        SQLres = None
        value = np.nan
        timestamp = currentdata.index
        try:
            statusvalue = currentdata[self.inputhbasetags].values.reshape(-1)
            value = np.max(statusvalue)
            #maxsensor = self.inputhbasetags[np.argmax(statusvalue)]
            #value = self.sensorinfodir[maxsensor]
        except Exception:
            value = np.nan

        return pd.DataFrame(np.array([[value]]), columns = self.outputhbasetags, index = timestamp),SQLres   