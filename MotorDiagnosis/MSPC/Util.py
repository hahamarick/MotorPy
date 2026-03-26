from typing import Tuple,List
from xml.etree.ElementTree import Element
import numpy as np
import pandas as pd
from .ConvertBits import ConvertBits
import datetime

TagType = Tuple[str,int, bool]        
MatrixD = np.ndarray
VectorD = np.ndarray
eps = np.finfo(np.float64).eps
hbasetimeformat = '%Y%m%d%H%M00'        

def isEmpty(stri):
    return stri is None or len(stri.strip()) == 0

def getOrElse(dicti, name, elsev): 
    return dicti[name] if dicti is not None and name in dicti else elsev

def getFullTagFromHbaseTag(topLevelBasename: str, hbaseTag: str) -> str:
    return hbaseTag

def mergeString(s1: str,s2: str):
    if (s1 is None):
        return s2
    elif (s2 is None):
        return s1
    else:
        return s1+s2
    
def getXMLChildsNodeAtrrib(node: Element):
    children = node.getchildren()
    return {elem.tag:elem for elem in children}
    
#x: Tuple[str, int] or Tuple[str, int, int]
def convertToLagTagFullName(x):
    if (x[1] != 0): return x[0]+".L" + str(x[1])
    else: return x[0]

def convertToFreqIndexTagFullName(x: TagType):
    if (x[1] != 0): return x[0]+".L"+ str(x[1])
    else: return x[0]
    
#a is list
def arrayToString(a, seperator: str) -> str:
    if a == None:
        return ""
    else:
        if len(a) == 2:            
            a = a[-1]
        return seperator.join([str(s) for s in a])
    
def deconding(s: str):
    return s

def decondingVaiableArrayAsbiArrayDouble(s: str):
    if isEmpty(s):
        return List[List[np.double]]()
    else:
        return ConvertBits.toBiArrayVariableDouble(ConvertBits.stringToBytes(s), 0)

def decondingAsbiArrayDouble(s: str):
    if isEmpty(s):
        return []#List[List[np.double]]()
    else:
        return ConvertBits.toBiArrayDouble(ConvertBits.stringToBytes(s), 0)
    
def decondingAsArrayDouble(s: str):
    if isEmpty(s):
        return []#List[np.double]()
    else:
        return ConvertBits.toArrayDouble(ConvertBits.stringToBytes(s), 0)
  
def decondingAsArrayInt(s: str):
    if isEmpty(s):
        return []#List[int]()
    else:
        ConvertBits.toArrayInt(ConvertBits.stringToBytes(s), 0)
  
def decondingAsArraystr(s: str):
    if isEmpty(s):
        return []#List[str]()
    else:
        return ConvertBits.toArrayString(ConvertBits.stringToBytes(s), 0)

def decondingAsstr(s: str):
    if isEmpty(s):
        return ""
    else: 
        bytesi = ConvertBits.stringToBytes(s)
        return ConvertBits.toManualString(ConvertBits.stringToBytes(s), 0, bytesi.length)
    
def decondingAsInt(s: str):
    if isEmpty(s):
        return np.iinfo(np.int32).max
    else:
        return ConvertBits.toInt(ConvertBits.stringToBytes(s), 0)
  
def decondingAsDouble(s: str):
    if isEmpty(s):
        return np.nan
    else:
        return ConvertBits.toDouble(ConvertBits.stringToBytes(s), 0)
    
def listToNumpy(listdata):
    if listdata is None:
        return None
    else:
        return np.array(listdata)

def getHbaseCurrentTimePostfix():
    current = datetime.datetime.now()
    return current.strftime(hbasetimeformat)

#timestamp: datetime.datetiem or pandas._libs.tslibs.timestamps.Timestamp
def convertHbaseTimePostfix(timestamp):
    return timestamp.strftime(hbasetimeformat)

def appendHbaseTimeToTag(tags, timestr):
    return tags + '-' + timestr

def splitHbaseTagAsTagAndTime(s):
    index = s.rfind('-')
    if index == -1:
        return (None,None)
    else:
        return (s[0:index], s[index+1:])


def calculateTimeStampFromTimeAndInterval(datetime_str, intervalsec):
    time = datetime.datetime.strptime(datetime_str, hbasetimeformat)
    time = time + datetime.timedelta(seconds=intervalsec)
    return convertHbaseTimePostfix(time)


def convertSQLTimeFormat(timestamp):
    return timestamp.strftime('%Y-%m-%d %H:%M:00')

def dropHbaseTimeFromRowKey(rowKeys):
    index = rowKeys.index('-')
    if index != -1:
        return rowKeys[:index]
    else:
        return rowKeys

def getModelNameWithSubFileName(fileName: str):
    if (fileName.index("lgm") == -1):
        return fileName + ".lgm"
    else:
        return fileName    

def splitHbaseVector(data, hbasedatatags_vector):
    def __splitHbaseVector(tag):
        hbasedata = data[tag].iloc[0]           
        npdata = np.array([v for v in hbasedata.split(',')])
        c = len(npdata)//3
        hbasedatacolumns = [tag + "_" + np.str(np.float(s.strip())) + "X" for s in npdata[:c]]
        npdata = np.array([float(v) for v in npdata[-c:]])
        return pd.DataFrame(data = npdata.reshape(1,-1), columns = hbasedatacolumns, index = data.index)        

    allcol = list(data.columns)
    novectorcol = list(set(allcol) - set(hbasedatatags_vector))
    added_data = [data[novectorcol].apply(pd.to_numeric, args=('coerce',))]    

    for tag in hbasedatatags_vector:
        if tag in allcol:
            try:   
                added_data.append(__splitHbaseVector(tag))
            except Exception:
                pass   
    data = pd.concat(added_data,axis=1)
    return data  
    
def splitHbaseVectorAndRetainAllInfo(hbasedata: str, splitdata = False):
    try:
        npdata = np.array([float(v) for v in hbasedata.split(',')])
        c = len(npdata)//3
    except Exception:    
        return None
    if splitdata:
        return (npdata[:c],npdata[c:2*c],npdata[-c:])
    else:
        return npdata
    
def mergeDataFrame(dfs, axis=1):
    dfs = [df for df in dfs if df is not None]
    if len(dfs) == 0:
        return pd.DataFrame([])
    return pd.concat(dfs, axis=axis)

def checkNaNHbaseOutputTagName(df, Logger):
    cols = df.columns
    if ('TagName' in cols and 'HbaseOutputTagName' in cols):
        if (len(df[df['HbaseOutputTagName'].isna()]) > 0):
            Logger.logger.error("some tags has no corresponding hbase output tagname: " + str(list(df[df['HbaseOutputTagName'].isna()]['TagName'])))
            return df[~df['HbaseOutputTagName'].isna()]
    return df
