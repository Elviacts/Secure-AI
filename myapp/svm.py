from sklearn import datasets

from sklearn.metrics import confusion_matrix

from sklearn.model_selection import train_test_split

from sklearn.svm import SVC

# loading the iris dataset

from joblib import dump, load




def predict(feat):





    svc = load('phish_model.joblib')

    p = svc.predict([feat])

    print(p)

    return p[0]



print(predict([11 ,48 ,32 ,49, 4308 ,61 ,72 ,3 ,92 ,101 ,4 ,122, 24 ,143 ,151, 1, 173, 1 ,191,201]))