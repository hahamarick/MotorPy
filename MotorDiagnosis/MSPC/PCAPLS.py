from .Util import MatrixD,VectorD,eps
from .Logger import Logger
#from .ModelDataInit import *
from typing import List
from builtins import isinstance
import numpy as np
class PCAPredictionRes:
    def __init__(self, predX: MatrixD, spe: VectorD, t2: VectorD, scores: MatrixD):
        self.predX = predX
        self.spe = spe
        self.t2 = t2
        self.scores = scores
        
class PCAPredictionException(Exception):
    def __init__(self, msg: str):
        self.msg = msg
    def __str__(self):
        return self.msg


class PLSPredictionRes:
    def __init__(self, predY: MatrixD, spe: VectorD, t2: VectorD, scoresX: MatrixD, scoresY: MatrixD, resY: MatrixD):
        self.predY = predY
        self.spe = spe
        self.t2 = t2
        self.scoresX = scoresX
        self.scoresY = scoresY
        self.resY = resY


class PLSPredictionException(Exception):
    def __init__(self, msg: str):
        self.msg = msg
    def __str__(self):
        return self.msg
 
class PCAPrediction:
    logger = Logger.logger
    @staticmethod
    def getEmptyResult():
        return PCAPredictionRes(None, None, None ,None)

    #X: modified X
    @staticmethod
    def __caulculatePCAOnlineImpl(X: MatrixD, loadings: MatrixD, varT: VectorD) -> PCAPredictionRes:
        (mx, pc) = loadings.shape
        (n, mxX) = X.shape
        if mxX != mx or len(varT) != pc:
            raise PCAPredictionException("invalid size")


        if isinstance(varT,List):
            varT = np.array(varT)
    
        notnafilter = (~np.isnan(X)).astype('int8')
        X[np.isnan(X)] = 0
        P = loadings#mx by pc
        T = np.dot(X,P)#n by pc
        LW = np.sum(np.power(notnafilter.reshape(n,mx,1) * P.reshape(1,mx,pc),2),axis=1)
        scores = T / (LW + eps)#n by pc
        t2 = np.sum(np.power(scores,2)/(varT + eps),axis=1)#n by 1        
        resX = X - np.dot(scores, P.T)#n by mx
        spe = np.sum(np.power(resX * notnafilter, 2), axis=1)
        predX = np.dot(scores,P.T)#n by mx
        return PCAPredictionRes(predX, spe, t2 ,scores)
 
        #scala code as below
        #dimession varT: pc * 1
        #T = X * P for PrimaryComponentCount, dimession P: mx * pc, T: , X: n * mx
        #X ~ T * P'
        '''for (i<-0 until n) {
          //get row i
          val rowX = MatrixDUtil.getRowMReplaceNaN(X, i, 0.0)
          val tempXpred = MatrixDUtil.getEmptyV(mx);
          for (j <- 0 until pc) {
            var tmp = 0.0;
            var LW = 0.0;
            for (k <-0 until mx; if !(X(i)(k) equals Double.NaN) ) {
              LW += loadings(k)(j) * loadings(k)(j);
              tmp += rowX(k) * loadings(k)(j);
            }
    
            if (LW != 0) scores(i)(j) = tmp / LW;
            else scores(i)(j) = tmp
              for (k <- 0 until mx) {
                rowX(k) -= scores(i)(j) * loadings(k)(j);
                tempXpred(k) += scores(i)(j) * loadings(k)(j);
            }
            if (scala.math.abs(varT(j)) > 1.0e-10)
              t2(i) += scores(i)(j) * scores(i)(j) / varT(j);
          }
    
          for (k <- 0 until mx) {
            if (!(X(i)(k) equals Double.NaN))
              predX(i)(k) = X(i)(k) - rowX(k);
            else
              predX(i)(k) = tempXpred(k);
            spe(i) += rowX(k) * rowX(k);
          }'''
    
    #vector is treated as row 1 matrix
    #X: modified X, 
    #pca: ModelDataInit.PCA
    @staticmethod
    def caulculatePCAOnline(X:VectorD, pca) -> PCAPredictionRes:
        return PCAPrediction.__caulculatePCAOnlineImpl(X, pca.loadings, pca.varT)
    
class PLSPrediction:
    logger = Logger.logger
    @staticmethod
    def getEmptyResult():
        return PLSPredictionRes(None, None, None ,None, None, None)
    
    @staticmethod
    def __caulculatePLSOnlineImpl(X: MatrixD, Y: MatrixD, Xloadings: MatrixD,
        Yloadings: MatrixD, W: MatrixD, varT: VectorD) -> PCAPredictionRes:
        #W: cx * pcs
        #XLoadings: cx * pcs
        #YLoadings: cy * pcs      
        (nx, pcx) = Xloadings.shape       
        (my, pcy) = Yloadings.shape
        (n, cx) = X.shape
        (m, cy) = Y.shape
        if cx != nx and len(varT) != pcy and n != m and my != cy and pcx != pcy:
            raise PLSPredictionException("invalid size")
        pcs = pcx
        if isinstance(varT,List[np.double]):
            varT = np.array(varT)
        
        notnafilterX = (~np.isnan(X)).astype('int8')
        X[np.isnan(X)] = 0 
        WTW = np.sum(np.power(notnafilterX.reshape(n,cx,1) * W.reshape(1,cx,pcx),2),axis=1)# n by pcs
        subT = np.dot(X,W) / (WTW + eps)# n by pcs
        scoresX = subT
        res = (X - np.dot(scoresX,Xloadings.T))
        spe = np.sum(np.power(res * notnafilterX, 2),axis=1)
        t2 = np.sum((subT * subT)/(varT + eps),axis=1)
            
        notnafilterY = (~np.isnan(Y)).astype('int8')
        Y[np.isnan(Y)] = 0 
        TY = np.dot(Y,Yloadings)#m by pcs
        yloadingVar = np.sum(np.power(notnafilterY.reshape(m,cy,1) * Yloadings.reshape(1,cy,pcs),2),axis=1)# m by pcs
        scoresY = TY / (yloadingVar + eps)#m by pcs

        predY = np.dot(subT, Yloadings)#m by cy
        resY = Y - predY #m by cy
        return PLSPredictionRes(predY, spe, t2 ,scoresX, scoresY, resY)
    
        #scala code as below
        '''for (i <-0 until n) {
          #get row i
          val subX = MatrixDUtil.getRowMReplaceNaN(X, i, 0.0);    
          val Y_fill = MatrixDUtil.getRowMReplaceNaN(Y, i, 0.0);
          val subT = MatrixDUtil.getEmptyV(pcs);
          
          #t(i) = sum_j {  Xremaning(i,:) * w(:, j) / norm(w(:,j)) }
          #Xremaning = X - t * XLoading
          for (j <-0 until pcs) {
            var WTW = 0.0;
            subT(j) = 0.0;
            for (k <-0 until cx; if !(X(i)(k) equals Double.NaN) ) {
              WTW += W(k)(j) * W(k)(j);
              subT(j) += subX(k) * W(k)(j);            
            }
    
            subT(j) /= WTW;
            #Xremaning = X - t * XLoading
            for (k <-0 until cx)
              subX(k) -= subT(j) * Xloadings(k)(j);
          }
          
          for(j <-0 until pcs)
            scoresX(i)(j) = subT(j);
    
          spe(i) = 0;
          for (k <-0 until cx; if !(X(i)(k) equals Double.NaN) ) {
            spe(i) += subX(k) * subX(k);
          }
          
          #calculate t2, scoresY and PredY
          t2(i) = 0;
          var yloadingVar = 0.0;
          val tempYpred = MatrixDUtil.getEmptyV(cy);
          for (j <- 0 until pcs) {
            scoresY(i)(j) = 0.0;
            if (scala.math.abs( varT(j)) > 1.0e-10)
                t2(i) += subT(j) * subT(j) / varT(j);
            for (k <- 0 until cy) {      
               if (!(Y(i)(k) equals Double.NaN))
                   yloadingVar += Yloadings(k)(j) * Yloadings(k)(j);
               scoresY(i)(j) += Y_fill(k) * Yloadings(k)(j);  
               Y_fill(k) = Y_fill(k) - subT(j) * Yloadings(k)(j);
               tempYpred(k) += subT(j) * Yloadings(k)(j);
            }
            if (scala.math.abs(yloadingVar) > 1.0e-10)
              scoresY(i)(j) /= yloadingVar;
          }
          for (k <- 0 until cy) {
              if (!(Y(i)(k) equals Double.NaN))
                  predY(i)(k) = Y(i)(k) - Y_fill(k);
              else
                  predY(i)(k) = tempYpred(k);
          }
          for (k <- 0 until cy) {
            if (!(Y(i)(k) equals Double.NaN))
              resY(i)(k) = Y(i)(k) - predY(i)(k)
          }
        }'''

    #vector is treated as row 1 matrix
    #X: modified X, Y: modified X
    #pls: ModelDataInit.PLS
    @staticmethod
    def caulculatePLSOnline(X:VectorD, Y:VectorD, pls) -> PLSPredictionRes:
        return PLSPrediction.__caulculatePLSOnlineImpl(X.reshape, Y, pls.xLoadings, pls.yloadings, pls.w, pls.varT)
    