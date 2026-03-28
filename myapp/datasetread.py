import numpy as np

from sklearn.ensemble import RandomForestClassifier as rfc
#from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression as lr
from flask import jsonify

data = np.loadtxt(r"dataset.csv", delimiter=",")
# print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!_____________________________________________________________________")

print(data)

# Seperating features and labels
X = data[:, :-1]
y = data[:, -1]


from sklearn.metrics import confusion_matrix

import numpy as np
from sklearn.model_selection import train_test_split

from sklearn.svm import SVC

# loading the iris dataset

from joblib import dump, load



data_set=None





# dividing X, y into train and test data

def svmtrain(X,y):

    X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)

    svm_model_linear = SVC(kernel='linear', C=1).fit(X, y)



    dump(svm_model_linear, 'phish_model.joblib')

    svm_predictions = svm_model_linear.predict(X_test)

    print(len(X_test))

    print(svm_predictions)

# model accuracy for X_test

    accuracy = svm_model_linear.score(X_test, y_test)

    print("accuracy"+str(accuracy))


# creating a confusion matrix

    cm = confusion_matrix(y_test, svm_predictions)

    print(cm)

svmtrain(X, y)