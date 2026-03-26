from .Util import MatrixD,VectorD,arrayToString
from .Logger import Logger
from enum import Enum
from typing import List
from typing import Tuple
import numpy as np
class MSPCFaultDiagnosis(object):
    logger = Logger.logger
    class MSCPLimitEmun(Enum):
        L99 = "99%"
        L95 = "95%"
        L90 = "90%"

    class MSCPTypeEmun(Enum):
        SPE = "SPE"
        T2 = "T2"
        ALL = "All"
        
    @staticmethod
    def getMSPCARLimitValue(Limittype, Limits: List[np.double], T2: bool):
        convertToIndex = {
            MSPCFaultDiagnosis.MSCPLimitEmun.L99:0,
            MSPCFaultDiagnosis.MSCPLimitEmun.L95:1,
            MSPCFaultDiagnosis.MSCPLimitEmun.L90:2
        }
        if(T2):
            return Limits[convertToIndex[Limittype]]
        else:
            if Limittype == MSPCFaultDiagnosis.MSCPLimitEmun.L99:
                return Limits[0]
            else:
                return Limits[1]     

    @staticmethod
    def calculateSPEIfAbnormal(modelLimit: str, SPE: np.double, SPELimits: List[np.double]) -> bool:
        #for SPE only 95 and 99 (90 is same as 95)
        if modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L90 or modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L95:
            return SPE >= SPELimits[0]
        elif modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L99:
            return SPE >= SPELimits[1]
        else:
            return False
        
    @staticmethod
    def calculateT2IfAbnormal(modelLimit: str, T2: np.double, T2Limits: List[np.double]) -> bool:
        #for SPE only 95 and 99 (90 is same as 95)
        if modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L90:
            return T2 >= T2Limits[0]
        elif modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L95:
            return T2 >= T2Limits[1]
        elif modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L99:
            return T2 >= T2Limits[2]
        else:
            return False

    @staticmethod
    #return 1: SPE abnormal  1: T2 abnormal,  0: normal
    def calculateIfAbnormal(modelType: str, modelLimit: str,
        T2v: np.double, SPEv: np.double, T2Limits: List[np.double], SPELimits: List[np.double]):
        if modelType == MSPCFaultDiagnosis.MSCPTypeEmun.ALL:
            if MSPCFaultDiagnosis.calculateSPEIfAbnormal(modelLimit, SPEv, SPELimits) \
                or MSPCFaultDiagnosis.calculateT2IfAbnormal(modelLimit, T2v, T2Limits):
                return 1
            else:
                return 0
        elif modelType == MSPCFaultDiagnosis.MSCPTypeEmun.T2:
            if MSPCFaultDiagnosis.calculateT2IfAbnormal(modelLimit, T2v, T2Limits):
                return 1
            else:
                return 0
        elif modelType == MSPCFaultDiagnosis.MSCPTypeEmun.SPE:
            if MSPCFaultDiagnosis.calculateSPEIfAbnormal(modelLimit, SPEv, SPELimits):
                return 1
            else:
                return 0
        else:
            return 0

    @staticmethod
    def getLimitValue(modelLimit: str, T2orSPElimit: List[np.double], T2: bool) -> np.double:
        normalFactor = 1.0    
        if T2 and T2orSPElimit is not None and len(T2orSPElimit) >= 3:
            if modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L90:
                normalFactor = T2orSPElimit[0]
            elif modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L95:
                normalFactor = T2orSPElimit[1]
            elif modelLimit == MSPCFaultDiagnosis.MSCPLimitEmun.L99:
                normalFactor = T2orSPElimit[2]
        elif T2orSPElimit is not None and len(T2orSPElimit) >= 2:
            if modelLimit != MSPCFaultDiagnosis.MSCPLimitEmun.L99:
                normalFactor = T2orSPElimit[0]
            else:
                normalFactor = T2orSPElimit[1]
        return normalFactor;
    
    @staticmethod
    def convertLimitToNomral(modelLimit: str, inv: np.double, T2orSPElimit: List[np.double],
        T2: bool) -> np.double:
        #L90=1, L95=2, L99=3
        normalFactor = MSPCFaultDiagnosis.getLimitValue(modelLimit, T2orSPElimit, T2)
        return inv/normalFactor

    @staticmethod
    def __calCulateStatusImpl(resY: MatrixD, stdandardMean: MatrixD) -> Tuple[str, str]:
        (lastest, count) = resY.shape
        suc = True
        if stdandardMean is None:
            suc = False
        (stdmeanr, _) = stdandardMean.shape
        if suc == False or stdmeanr != count:
            MSPCFaultDiagnosis.logger.error("calculate PLS status fails (PLS model has invalid prediction variable count)");
            return ("","")
        
        else:
            limits = np.zeros(count * 2)  #MatrixDUtil.getEmptyV(count * 2)//min_var1 max_var1, min_var2 max_var2...
            res = [0] * count
            for i in range(count):
                limits[i*2] = -stdandardMean[i,1] + stdandardMean[i,0]
                limits[i*2+1] = stdandardMean[i,1] + stdandardMean[i,0]
                if resY[lastest-1,i] > limits[i*2] \
                    and resY[lastest-1, i] < limits[i*2+1]:
                    res[i] = "1"
                else:
                    res[i] = "0"

            (arrayToString(res, ","), arrayToString(limits, ","))

    #For PLS
    #calculate the latest only
    #pls: ModelDataInit.PLS
    @staticmethod
    def calCulateStatus(resY: VectorD, pls) -> Tuple[str, str]:
        MSPCFaultDiagnosis.__calCulateStatusImpl(resY.reshape(1,-1), pls.RESYStdAndMean)
    