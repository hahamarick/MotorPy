from .Util import VectorD, MatrixD, eps
from MotorDiagnosis.MSPC.PCAPLS import PCAPredictionRes, PLSPredictionRes
import numpy as np
class ContributionCalculate:
    @staticmethod
    def __getT2ContributionPCAPLSImpl(testX: VectorD, testT: VectorD,
        rawDataAverage: VectorD,  sumScores: VectorD, varT: VectorD,
        loadings: MatrixD) -> VectorD:
        def getW(T_from: VectorD, T_to: VectorD) -> VectorD:            
            dt2 = np.power(T_to  - T_from, 2)/(varT + eps).reshape(1, -1) #c 
            p2 = np.power(loadings, 2)#n by c
            return np.sqrt(np.sum(dt2 * p2, axis=1))#n by 1  
        X_avg_from = testX
        X_avg_to = rawDataAverage
        w = getW(testT, sumScores)
        return w * (X_avg_from - X_avg_to)
        #scala code as below
        '''(0 until loadings.size).toArray.map {
              i => {
                var tmpw = 0.0
                val loading = loadings(i)
                for (j <- 0 until T_to.size) {
                  var dt2 = pow(T_to(j) - T_from(j),2)
                  if (varT(j) != 0) dt2 /= varT(j)
                  val p2 = pow(loading(j), 2)
                  tmpw += dt2*p2
                }
                sqrt(tmpw)
              }
            }
        
            val w = getW(testT, sumScores)
            for(i <-0 until w.size) {
              val X_avg_from = testX(i)
              val X_avg_to = rawDataAverage(i)
              w(i) = w(i)*(X_avg_from - X_avg_to)
            }
            w
          } '''

    #pca:  ModelDataInit.PCA
    @staticmethod
    def getT2ContributionPCA(testX: VectorD, calRes: PCAPredictionRes, pca) -> VectorD:
        return ContributionCalculate.__getT2ContributionPCAPLSImpl(testX, calRes.scores[0], pca.rawDataAverage,
        pca.sumScores, pca.varT, pca.loadings)

    #pls: ModelDataInit.PLS
    @staticmethod
    def getT2ContributionPLS(testX: VectorD, calRes: PLSPredictionRes, pls) -> VectorD:
        return ContributionCalculate.__getT2ContributionPCAPLSImpl(testX, calRes.scoresX[0], pls.rawDataAverage,
        pls.sumScores, pls.varT, pls.loadings)

    @staticmethod
    def getSPEXContributionE(e: VectorD, R2XV: MatrixD, PrimaryComponentCount: int):
        R2Vcum = R2XV[:,PrimaryComponentCount-1]
        R2Vcum[np.isnan(R2Vcum)] = 0
        R2Vcum_sum = np.sum(R2Vcum)        
        return np.sqrt((R2XV[:,PrimaryComponentCount-1])/(R2Vcum_sum + eps))*e

    @staticmethod
    def __getSPEXContributionPCAPLSImpl(testX: VectorD, testT: VectorD, loadings: MatrixD, R2XV: MatrixD, 
        PrimaryComponentCount: int):
        tmp = testT.reshape(1,-1) * loadings    
        tmp[np.isnan(tmp)] = 0        
        e = testX - np.sum(tmp,axis=1)    
        return ContributionCalculate.getSPEXContributionE(e, R2XV, PrimaryComponentCount)
    
    #pca: ModelDataInit.PCA
    @staticmethod
    def getSPEXContributionPCA(testX: VectorD, calRes: PCAPredictionRes,
        pca) -> VectorD: #Array[Double]:
        return ContributionCalculate.__getSPEXContributionPCAPLSImpl(testX, calRes.scores[0], pca.loadings, pca.r2xv, pca.pcs)
    #pls: ModelDataInit.PLS
    @staticmethod
    def getSPEXContributionPLS(testX: VectorD, calRes: PLSPredictionRes,
        pls)-> VectorD: #Array[Double]:
        return ContributionCalculate.__getSPEXContributionPCAPLSImpl(testX, calRes.scoresX[0], pls.loadings, pls.r2xv, pls.pcs)
    