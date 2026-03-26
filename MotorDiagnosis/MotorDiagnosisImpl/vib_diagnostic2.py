import os
os.environ["PATH"] += os.pathsep + r'C:\Program Files (x86)\Graphviz2.38\bin'

from matplotlib.colors import ListedColormap
from sklearn import tree
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from joblib import dump, load
from subprocess import call
import matplotlib.pyplot as plt
import numpy as np
from sklearn import tree

class VibDiagnositc2(object):
    __n_estimations = 10
    __max_features = 0.8
    __min_samples_split = 0.2
    __RFModel = None
    Model = None

    @staticmethod
    def initModel(n_estimations=10, max_features=0.8, min_samples_split=0.2):
        VibDiagnositc2.__n_estimations = n_estimations
        VibDiagnositc2.__max_features = max_features
        VibDiagnositc2.__min_samples_split = min_samples_split
        VibDiagnositc2.__RFModel = RandomForestClassifier(criterion='gini', n_estimators=VibDiagnositc2.__n_estimations, max_features=VibDiagnositc2.__max_features,
                                           min_samples_split=VibDiagnositc2.__min_samples_split, random_state=None)

    @staticmethod
    def trainModel(X, y):
        VibDiagnositc2.__RFModel.fit(X, y)
        Model = []
        for dtree in VibDiagnositc2.__RFModel:
            Model.append(dtree)
        return Model

    @staticmethod
    def saveModel(Model, ModelName='RFModel'):
        dump(Model, '{}.joblib'.format(ModelName))

    @staticmethod
    def loadModel(ModelName='RFModel'):
        return load('{}.joblib'.format(ModelName))

    @staticmethod
    def updateModel(Model, X, y, update_index):
        for idx in update_index:
            dtree = DecisionTreeClassifier(max_features=VibDiagnositc2.__max_features, min_samples_split=VibDiagnositc2.__min_samples_split)
            Model[idx] = dtree.fit(X, y)
        return Model

    @staticmethod
    def predModel(RFModel, data):
        res = []
        for idx, dtree in enumerate(RFModel):
            res.append(dtree.predict(data))
        return np.around(np.mean(np.asarray(res), axis=0)), res

    @staticmethod
    def calModelPerformance(y, y_pred):
        RMS = np.zeros(len(y_pred))
        ACC = np.zeros(len(y_pred))
        for idx, y_ in enumerate(y_pred):
            RMS[idx] = np.sum((y_-y)**2)
            ACC[idx] = np.around((np.sum(y == y_) / len(y)) * 100, decimals=3)
        return RMS, np.mean(ACC)

    @staticmethod
    def OutputRules(Model):
        for tree_idx, tree in enumerate(Model):
            # assert tree.value.shape[1] == 1  # no support for multi-output
            print('TREE RULES : {}'.format(tree_idx))

            iterator = enumerate(zip(tree.children_left, tree.children_right, tree.feature, tree.threshold, tree.value))
            for node_idx, data in iterator:
                left, right, feature, th, value = data

                # left: index of left child (if any)
                # right: index of right child (if any)
                # feature: index of the feature to check
                # th: the threshold to compare against
                # value: values associated with classes

                # for classifier, value is 0 except the index of the class to return
                class_idx = np.argmax(value[0])

                if left == -1 and right == -1:
                    print('{} LEAF: return class={}'.format(node_idx, class_idx))
                else:
                    print('{} NODE: if feature[{}] < {} then next={} else next={}'.format(node_idx, feature, th, left, right))

    @staticmethod
    def plot_decision_regions(X, y, classifier, resolution=0.02):
        # setup marker generator and color map
        markers = ('s', 'x', 'o', '^', 'v')
        colors = ('red', 'blue', 'lightgreen', 'gray', 'cyan')
        cmap = ListedColormap(colors[:len(np.unique(y))])
        # plot the decision surface
        x1_min, x1_max = X[:, 0].min() - 1, X[:, 0].max() + 1
        x2_min, x2_max = X[:, 1].min() - 1, X[:, 1].max() + 1
        xx1, xx2 = np.meshgrid(np.arange(x1_min, x1_max, resolution), np.arange(x2_min, x2_max, resolution))
        Z = classifier.predict(np.array([xx1.ravel(), xx2.ravel()]).T)
        Z = Z.reshape(xx1.shape)
        plt.contourf(xx1, xx2, Z, alpha=0.4, cmap=cmap)
        plt.xlim(xx1.min(), xx1.max())
        plt.ylim(xx2.min(), xx2.max())

         # plot class samples
        for idx, cl in enumerate(np.unique(y)):
            plt.scatter(x=X[y == cl, 0], y=X[y == cl, 1], alpha=0.8, c=cmap(idx), marker=markers[idx], label=cl)

    @staticmethod
    def plot_decision_regions2(X, y, classifier, test_idx=None, resolution=0.02):
        # setup marker generator and color mapA Tour of Machine Learning Classifiers Using Scikit-learn
        markers = ('s', 'x', 'o', '^', 'v')
        colors = ('red', 'blue', 'lightgreen', 'gray', 'cyan')
        cmap = ListedColormap(colors[:len(np.unique(y))])
        # plot the decision surface
        x1_min, x1_max = X[:, 0].min() - 1, X[:, 0].max() + 1
        x2_min, x2_max = X[:, 1].min() - 1, X[:, 1].max() + 1
        xx1, xx2 = np.meshgrid(np.arange(x1_min, x1_max, resolution), np.arange(x2_min, x2_max, resolution))
        Z = classifier.predict(np.array([xx1.ravel(), xx2.ravel()]).T)
        Z = Z.reshape(xx1.shape)
        plt.contourf(xx1, xx2, Z, alpha=0.4, cmap=cmap)
        plt.xlim(xx1.min(), xx1.max())
        plt.ylim(xx2.min(), xx2.max())
        # plot all samples
        for idx, cl in enumerate(np.unique(y)):
            plt.scatter(x=X[y == cl, 0], y=X[y == cl, 1], alpha=0.8, c=cmap(idx), marker=markers[idx], label=cl)

        # highlight test samples
        if test_idx:
            X_test, y_test = X[test_idx, :], y[test_idx]
            plt.scatter(X_test[:, 0], X_test[:, 1], c='', alpha=1.0, linewidths=1, marker='o', s=55, label='test set')

    @staticmethod
    def plotRes(y_test, y_pred):
        plt.figure()
        plt.plot(y_test, 'b')
        plt.plot(y_pred, 'r--')
        plt.show()

    @staticmethod
    def OutputDocPng(Model, y):
        ## output doc and png
        for tree_idx, dtree in enumerate(Model):
            dot_data = tree.export_graphviz(dtree, out_file='tree_{}.dot'.format(tree_idx), class_names=np.unique(y).astype(str).tolist(),
                                            filled=True, rounded=True, special_characters=True)
            call(['dot', '-Tpng', 'tree_{}.dot'.format(tree_idx), '-o', 'tree_{}.png'.format(tree_idx), '-Gdpi=800'])

    @staticmethod
    def calMSPCDisgnosticValue(raw_data=None):
        if raw_data is None:
            raw_data = '0.1,0.2,0.25,0.33,0.43,0.5,0.67,0.75,0.8,0.9,1,1.5,2,2.5,3,3.5,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,' \
                       '3,6,7.5,9.9,12.9,15,20.1,22.5,24,27,30,45,60,75,90,105,120,150,180,210,240,270,300,330,360,390,420,450,480,510,540,' \
                       '570,600,0.068833,0.23593,0.23593,0.23593,0.359766,0.359766,0.046377,0.046377,0.046377,0.025554,0.124769,0.068148,0.147533,0.448407,0.217748,0.626587,0.144905,0.158873,0.049195,0.137082,0.186461,0.063557,0.113632,0.068493,0.04717,0.014101,0.013645,0.00299,0.001306,0.002839,0.003413,0.002775,0.001245'
            raw_data = np.array([float(v) for v in raw_data.split(',')])

        idx = np.int(raw_data.shape[0] / 3)
        FrequencyFeatureOctaveBasic = raw_data[0:idx]
        FreqExtractFrequency = raw_data[idx:2 * idx]
        FreqExtractValue = raw_data[2 * idx:]

        ## Judge Feature vector variables is in FrequencyFeatureOctaveBasic
        FeatureVectorVariables = np.array([0.5, 1, 1.5, 2, 3, 4, 5])
        FeatureVectorVariables = np.around(FeatureVectorVariables, decimals=1).tolist()
        FrequencyFeatureOctaveBasic = np.around(FrequencyFeatureOctaveBasic, decimals=2).tolist()
        if not set(FeatureVectorVariables).issubset(FrequencyFeatureOctaveBasic):
            print("INPUT DATA FAILURE!")
            return -1

        VariableIndex = [FrequencyFeatureOctaveBasic.index(label) for label in FeatureVectorVariables]
        VariableVector = FreqExtractValue[VariableIndex]
        FreqencyVector = FreqExtractFrequency[VariableIndex]

        data = VariableVector[:-1]
        VariableIndex = [FrequencyFeatureOctaveBasic.index(label) for label in np.around(np.array([3, 4, 5]), decimals=1).tolist()]
        data = np.concatenate((data, np.array([np.mean(FreqExtractValue[VariableIndex])])))    # X1~X6

        VariableIndex = [FrequencyFeatureOctaveBasic.index(label) for label in np.around(np.array([0.5, 1]), decimals=1).tolist()]
        ret = 1 if FreqExtractValue[VariableIndex[1]] <= FreqExtractValue[VariableIndex[0]] else 0    # X7
        data = np.concatenate((data, np.array([ret])))   # 8
        data = np.concatenate((data, np.array([0, 0, 0, 0, 0, 0, 0])))     # X9~X15
        data = data.reshape((-1, data.shape[0]))

        Model = VibDiagnositc2.loadModel(r'C:\Users\970360\PycharmProjects\MotorPy\RFModel')
        res, _ = VibDiagnositc2.predModel(Model, data)
        return res


if __name__ == '__main__':
    from MotorDiagnosis.MotorDiagnosisImpl.vib_diagnostic2 import VibDiagnositc2
    import pandas as pd

    csvFileName = r'C:\Users\970360\PycharmProjects\MotorPy\data\_itri\data_set.csv'
    csvdf = pd.read_csv(csvFileName)
    csvdf = csvdf[csvdf['Run'] == 1]

    feature_names = ['0.5X', '1.0X', '1.5X', '2.0X', '3.0X', '4.0X', 'avg of (3.0X, 4.0X, 5.0X)', '<0.5X', 'A>H', '2X, 3X > 1X', 'OA unstable', 'Phase unstable', 'Power freq', 'magnetic  freq', 'bearing freq']
    target_names = ['FaultNo']
    X = csvdf[feature_names].values
    y = csvdf[target_names].values[:, 0]

    RFModel = VibDiagnositc2.initModel(n_estimations=20, max_features=0.7, min_samples_split=0.2)
    Model = VibDiagnositc2.trainModel(X, y)

    res, y_pred = VibDiagnositc2.predModel(Model, X)
    yRMS, yACC = VibDiagnositc2.calModelPerformance(y, y_pred)

    UpdateFlag = True
    Accuracy = []
    Accuracy.append(yACC)
    for _ in range(200):
        if not UpdateFlag:
            continue
        update_index = np.argwhere(yRMS >= np.mean(yRMS)).reshape(-1)[:3]
        Model = VibDiagnositc2.updateModel(Model, X, y, update_index)
        res, y_pred = VibDiagnositc2.predModel(Model, X)
        yRMS, yACC = VibDiagnositc2.calModelPerformance(y, y_pred)
        Accuracy.append(yACC)

    # VibDiagnositc2.plotRes(y, res)
    # plt.figure(), plt.plot(Accuracy)

    VibDiagnositc2.saveModel(Model, 'RFModel')

    # VibDiagnositc2.OutputRules(Model)
    VibDiagnositc2.OutputDocPng(Model, y)
