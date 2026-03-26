from typing import List
import numpy as np
import sys
import ctypes
def toByte(x: int):
    return np.int32(x).astype(np.int8)

def isBigEndina(x = None):
    if x is None or x.dtype.byteorder == '=':
        return sys.byteorder != 'little' 
    else:
        return x.dtype.byteorder == '<'

def longBitsToDouble(x: np.int64):
    return np.float64(ctypes.c_double.from_buffer(ctypes.c_int64(x)))

def doubleToLongBits(x: np.float64):   
    return np.int64(ctypes.c_long.from_buffer(ctypes.c_double(x)))

def isEmpty(x):
    return x == None or len(x) == 0

class ConvertBits(object):
    def __init__(self):
        pass
    
    @staticmethod
    def getIntbytesi(x: np.int32) -> List[np.int8]:
        if isBigEndina(x):
            return [
                toByte((x >> 24)),
                toByte((x >> 16)),
                toByte((x >> 8)),
                toByte(x)]
        else:
            return [
                toByte(x),
                toByte(x >> 8),
                toByte(x >> 16),
                toByte(x >> 24)]
            
    @staticmethod
    def getLongbytesi(x: np.int64) -> List[np.int8]:
        if isBigEndina(x):
            return [
                toByte(x >> 56),
                toByte(x >> 48),
                toByte(x >> 40),
                toByte(x >> 32),
                toByte(x >> 24),
                toByte(x >> 16),
                toByte(x >> 8),
                toByte(x)]
        else:
            return [
                toByte(x),
                toByte(x >> 8),
                toByte(x >> 16),
                toByte(x >> 24),
                toByte(x >> 32),
                toByte(x >> 40),
                toByte(x >> 48),
                toByte(x >> 56)]
            
    @staticmethod
    def getStringbytesi(s: str) -> List[np.int8]:
        return [np.int8(i) for i in s.encode('UTF-8')]
    
    @staticmethod
    def getDoublebytesi(x: np.float64) -> List[np.int8]:
        return ConvertBits.getLongbytesi(doubleToLongBits(x));

    @staticmethod
    def toInt(bytesi: List[np.int8], index: int)-> int:
        bitm = 0x000000ff
        if len(bytesi) < 4:
            raise Exception("The length of the byte array must be at least 4 bytesi long.");
        if not isBigEndina():        
            #Little Endianness
            return (bitm & np.int64(bytesi[index + 3])) << 24 | \
                (bitm & np.int64(bytesi[index + 2])) << 16    | \
                (bitm & np.int64(bytesi[index + 1])) << 8     | \
                (bitm & np.int64(bytesi[index]))
        else:
            #Big Endianness
            return (bytesi(index))                      | \
                (bitm & np.int64(bytesi[index + 1])) << 8  | \
                (bitm & np.int64(bytesi[index + 2])) << 16        | \
                (bitm & np.int64(bytesi[index + 3])) << 24
                
    @staticmethod
    def toLong(bytesi: List[np.int8], index: np.int32) -> np.int64:
        bitm = 0x00000000000000ff
        if len(bytesi) < 8:
            raise Exception("The length of the byte array must be at least 8 bytesi long.");
        if not isBigEndina():
            #Little Endianness
            return (bitm & np.int64(bytesi[index + 7])) << 56  | \
                (bitm & np.int64(bytesi[index + 6])) << 48  | \
                (bitm & np.int64(bytesi[index + 5])) << 40  | \
                (bitm & np.int64(bytesi[index + 4])) << 32  | \
                (bitm & np.int64(bytesi[index + 3])) << 24  | \
                (bitm & np.int64(bytesi[index + 2])) << 16  | \
                (bitm & np.int64(bytesi[index + 1])) << 8   | \
                (bitm & np.int64(bytesi[index]))
        else:
            #Big Endianness
            return (bitm & np.int64(bytesi[index])) | \
                (bitm & np.int64(bytesi[index + 1])) << 8   | \
                (bitm & np.int64(bytesi[index + 2])) << 16  | \
                (bitm & np.int64(bytesi[index + 3])) << 24  | \
                (bitm & np.int64(bytesi[index + 4])) << 32  | \
                (bitm & np.int64(bytesi[index + 5])) << 40  | \
                (bitm & np.int64(bytesi[index + 6])) << 48  | \
                (bitm & np.int64(bytesi[index + 7])) << 56

    @staticmethod
    def toDouble(bytesi: List[np.int8], index: int) -> np.float64:
        if len(bytesi) < 8:
            raise Exception("The length of the byte array must be at least 8 bytesi long.");
        return longBitsToDouble(ConvertBits.toLong(bytesi, index));
      
    #original array is array[double,2] in c#
    @staticmethod
    def toBiArrayDouble(bytesi: List[np.int8], _: int) -> List[List[np.float64]]:
        if isEmpty(bytesi):
            return [[]]
        r = ConvertBits.toInt(bytesi, 0)
        c = ConvertBits.toInt(bytesi, 4)
        offset = 8
        res = []
        for _ in range (r):
            tmp = []
            for _ in range(c):
                tmp.append(ConvertBits.toDouble(bytesi, offset))
                offset += 8
            res.append(tmp)  
        return res
    
    #original array is array[array[double]] in c#
    @staticmethod
    def toBiArrayVariableDouble(bytesi: List[np.int8], _: int) -> List[List[np.float64]]:
        if isEmpty(bytesi):
            return [[]]
        r = ConvertBits.toInt(bytesi, 0)
        offset = 4
        res = []
        for _ in range(r):
            c = ConvertBits.toInt(bytesi, 4)
            offset += 4;
            tmp = []
            for _ in range(c):
                tmp.append(ConvertBits.toDouble(bytesi, offset))
            offset += 8  
        res.append(tmp)        
        return res
    
    @staticmethod
    def toManualString(bytesi: List[np.int8], index: int, length: int) -> str: 
        return bytearray(bytesi[index:index+length]).decode('utf8')
    
    @staticmethod
    def toArrayString(bytesi: List[np.int8], _: int):
        if isEmpty(bytesi):
            return []
        offset = 4;
        c = ConvertBits.toInt(bytesi, 0)
        res = []
        for _ in range(c):
            strbytesi = ConvertBits.toInt(bytesi, offset)
            offset += 4
            res.append(ConvertBits.toManualString(bytesi, offset, strbytesi))
            offset += strbytesi
        return res
    
    @staticmethod
    def toArrayDouble(bytesi: List[np.int8], _: int) -> List[np.float64]:
        if isEmpty(bytesi):
            return []
        c = ConvertBits.toInt(bytesi, 0)
        offset = 4;
        res = []
        for _ in range(c):
            res.append(ConvertBits.toDouble(bytesi, offset))
            offset += 8
        return res
    
    @staticmethod
    def toArrayInt(bytesi: List[np.int8], _: int) -> List[np.int32]:
        if isEmpty(bytesi):
            return []
        c = ConvertBits.toInt(bytesi, 0)
        offset = 4
        res = []
        for i in range(c):
            res[i] = ConvertBits.toInt(bytesi, offset)
            offset += 4
        return res
    
    @staticmethod
    def stringToBytes(s: str) -> List[np.int8]:
        words = s
        if isEmpty(words):
            return []
        bytesi = []
        for i in range(len(words)//2):
            high = ord(words[2*i])
            if( high < ord('A')):
                high -= ord('0')
            else:
                high += 10 - ord('A')

            low = ord(words[2*i+1])
            if(low < ord('A')):
                low -= ord('0')
            else:
                low += 10 - ord('A')
            bytesi.append(toByte(((high << 4) & 0xffff) + (low & 0xff)))    
        return bytesi
    
    @staticmethod
    def readUTF8():
        with open("importantutf8s.txt", encoding="utf-8") as ins:
            res = []
            for line in ins:
                res.append(line)
            if len(line) > 0:
                line[0] = line[0].replace("\uFEFF","")#remove BOM
            
        return [''.join(s) for s in res]#Prints the string content read from input stream