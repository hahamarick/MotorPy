from .Model import Model
from ..MSPC import Logger
import pandas as pd
import numpy as np
class ModelExample(Model):
    def __init__(self):
        self.Logger =  Logger.Logger.logger.logger
        self.modelUID = "ModelExample"
        #hbase tags for input data of this model (must be supplied, data of these tags will be retrieved by MainFlow)
        inputhbasetags = ["GTECH.9021.A1.H.Auto_Spectrum"] #"GTECH.9021.A1.H.Auto_Spectrum-XXXXXXX must be valid hbase row key in Hbase database
        
        outputhbasetags = ['test']#auxiliary data for this class (real hbase output tag will be decided by returned value of predict function)
        outputsqltags = ['test']#auxiliary data for this class (real sql output tag will be decided by returned value of predict function)
        
        persistentsize = 1#if you want persistent data to use in later time
        super(ModelExample, self).__init__(inputhbasetags, outputhbasetags, outputsqltags, persistentsize = persistentsize)
        
        
    def predict(self,hbasedata):
        #hbasedata is panda dataframe which include some tags stored in HBASE (data has been expanded for vector type)
        #you must call this one before any evaluation
        super(ModelExample, self).predict(hbasedata)
        
        #check if timestamp is newer than last calculated timestamp
        if (self.hasEvaluated()):
            self.Logger.warn("%s has been calcualted at current time %s" % (self.modeluid,str(hbasedata.index[0])))
            return (None, None)         
         
        #if you want persistent data to use in later time
        PERSISTENT = True
        if PERSISTENT:
            accum_data = super(ModelExample, self).persistentdata(self, hbasedata)
            self.Logger.info(accum_data.shape)
         
        timestamp = hbasedata.index
           
        #tags given in _init__ has been stored in self.outputhbasetags and self.outputsqltags for auxiliaries
        outputhbasetags = self.outputhbasetags
        outputsqltags = self.outputsqltags  

        #if you wnat to ignore this model return (None, None)
        #return (None, None)
        
        hbaseresult = np.zeros([1,len(outputhbasetags)])
        sqlresult = np.zeros([1,len(outputsqltags)])
        
        #return (hbaseresult one row panda dataframe  (row index must be timestamp) ,  
        # array of panda dataframe for sql result (row index can be anything) )
        return (pd.DataFrame(hbaseresult, columns = outputhbasetags, index = timestamp), [pd.DataFrame(sqlresult, columns = outputsqltags)])

#add this Model in Mainflow.loadingModels
