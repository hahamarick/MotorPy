from .Model import Model
from ..MSPC import Logger
import pandas as pd
import numpy as np
from ..MSPC.Util import checkNaNHbaseOutputTagName
class SPCLocationModel(Model):        
    def __init__(self, Sensordf, SensorHbaseOutputTagNamesdf):  
        self.Logger =  Logger.Logger.logger.logger
        LocationSensordf =  SensorHbaseOutputTagNamesdf[SensorHbaseOutputTagNamesdf['Direction']=='ALL'][['Location','Parameter_Name','Device_Sys_ID','HbaseOutputTagName']]
        LocationSensordf = pd.merge(Sensordf[Sensordf['Vibration_SPC']==True], LocationSensordf,\
            on =['Location','Device_Sys_ID','Parameter_Name'],how='left')
        self.LocationSensordf = LocationSensordf[['TagName','Parameter_Name','Location','Device_Sys_ID','Direction','HbaseOutputTagName']]\
            .groupby((['Location','Device_Sys_ID','Parameter_Name'])).apply(lambda x:pd.DataFrame([[list(x.TagName),x.HbaseOutputTagName]]\
            ,columns = ['TagNameList','HbaseOutputTagName']))
        self.LocationSensordf = checkNaNHbaseOutputTagName(self.LocationSensordf, self.Logger)    
        inputhbasetags = []
        outputhbasetags = []
        outputsqltags = []
        self.loctags = []
        for _, row in self.LocationSensordf.iterrows():
            self.loctags.append(row['TagNameList'])
            outputhbasetags.append(row['HbaseOutputTagName'].values[0])
            inputhbasetags.extend(row['TagNameList'])
        super(SPCLocationModel, self).__init__(inputhbasetags, outputhbasetags, outputsqltags)  

        
    def predict(self,currentdata):
        super(SPCLocationModel, self).predict(currentdata)
        if (self.hasEvaluated()):
            return (None,None)
        SQLres = None
        timestamp = currentdata.index
        def __calculateLevel(tags):            
            v = -1
            try:
                levels = currentdata[tags].values.astype(int)[-1]
                levels = levels[np.where(levels>=0)[0]]
                if len(levels) == 0:
                    v = -1
                else:
                    v = np.max(levels)
                if v < 0:
                    v = -1
                else:
                    v = int(v)
            except Exception:
                v = -1
            return v

        values = []  
        for tags in self.loctags:
            values.append(__calculateLevel(tags))

        return pd.DataFrame(np.array(values).reshape(1,-1), columns = self.outputhbasetags, index = timestamp),SQLres