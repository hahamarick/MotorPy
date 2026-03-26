from typing import List
from enum import Enum
from .Logger import Logger
import numpy as np
class ScaleFunctionType(Enum):
    UV = 1
    MEANCENTER = 2

class TransformFunctionType(Enum):
    LINEAR = 1  # y = ax+b
    LOG = 2 # y = -Log10(ax+b)
    NEGLOG = 3 # y = -Log10(ax+b)
    EXPONENTIAL = 4 # y = Exp(ax+b)
    POWER = 5 # y = Pow(ax+b,c)
    LOGIT = 6 #y = Log10((x-a)/(b-x))

class ModifyException(Exception):
    def __init__(self, msg: str):
        self.msg = msg
    def __str__(self):
        return self.msg

#Transform => Lag => Scale
class BaseModify(object):
    def __init__(self, name: str,  columns: List[str]):
        self.name = name
        self.columns = columns
        self.logger = Logger.logger

    def findIndexBsae(self, colName: str):
        if colName in self.columns:
            return self.columns.index(colName)
        else:
            return -1
        
    def Modify(self, colName: str, value: np.double) -> np.double :
        return value
 
    def ModifyArray(self, colNames: List[str], value: List[List[np.double]]) -> List[List[np.double]]:
        return value

    def InverseModify(self, colName: str, value: np.double) -> np.double:
        return value
    
    def InverseModifyArray(self, colNames: List[str], vaues: List[List[np.double]])-> List[List[np.double]]:
        return vaues
 
    def ModifyNumpy(self, colNames: List[str], values: np.array):
        return values

    def InverseModifyNump(self, colNames: List[str], values: np.array):
        return values