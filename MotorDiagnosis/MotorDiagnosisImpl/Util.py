#from ..MSPC.Logger import Logger
from ..MSPC.Util import convertHbaseTimePostfix
from datetime import datetime
import numpy as np
from builtins import isinstance
class Util(object):
    @staticmethod
    def composeRwoKeyv1(tag, currentTimeString):
        if not isinstance(tag,str):
            print(tag)
        return tag + "-" + currentTimeString
     
    @staticmethod
    def getCurrentTimeForHbasePostfix():
        return convertHbaseTimePostfix(datetime.now())
     
    @staticmethod
    def makeRowKeyValuePair(tagValuePairs, userSpecifyTime = None):
        rowKeyValuePairs = list()
        if userSpecifyTime == None:
            currentTimeString = Util.getCurrentTimeForHbasePostfix()
        else:
            currentTimeString = userSpecifyTime
        for tagValuePair in tagValuePairs:
            rowKeyValuePairs.append((Util.composeRwoKeyv1(tagValuePair[0],\
            currentTimeString),tagValuePair[1]))
        return (rowKeyValuePairs, currentTimeString)
    
    @staticmethod
    def convert1DNumpyIfNotDoubleToStr(data, seperateChar = ','):
        if data is None:
            return ""
        elif isinstance(data, np.ndarray):
            return seperateChar.join([str(v) for v in data.reshape(-1)])
        elif data == np.nan:
            return np.nan
        else:
            return str(data)
    
    @staticmethod
    def convert1DNumpyToStr(data, seperateChar = ','):
        if data is None:
            return ""
        else:
            return seperateChar.join([str(v) for v in data])

    @staticmethod
    def convertListToStr(listData, seperateChar = ','):
        if listData is None:
            return ""
        else:
            return seperateChar.join(str(data) for data in listData)
