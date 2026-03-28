import os
import joblib
import numpy as np
import myapp.feature_extraction
from sklearn.ensemble import RandomForestClassifier as rfc
from sklearn.model_selection import train_test_split


def getResult(url):
    """Return (label, confidence_percent) using a persisted model.
    If a saved model does not exist, train one from dataset.csv and save it.
    """
    print(url, 'getResult')

    model_path = os.path.join(os.path.dirname(__file__), 'phish_model.joblib')

    clf = None
    accuracy = '0'
    model_loaded = False

    # Load model only (do NOT train here). Training should be done separately
    if os.path.exists(model_path):
        try:
            loaded = joblib.load(model_path)
            # Support dict format { 'model': clf, 'accuracy': acc }
            if isinstance(loaded, dict) and 'model' in loaded:
                clf = loaded['model']
                accuracy = str(loaded.get('accuracy', accuracy))
            else:
                clf = loaded
            model_loaded = True
            print(f"[phish_model] Loaded model from {model_path}")
        except Exception as e:
            print(f"[phish_model] Failed to load model: {e}")
            clf = None
    else:
        print(f"[phish_model] Model file not found at {model_path}. Please run train_model.py once to create it.")

    # Generate features for the input URL
    try:
        print(f"[phish_model] Generating features for URL: {url}")
        features = myapp.feature_extraction.generate_data_set(url)
        print(f"[phish_model] Generated {len(features)} features")
        X_new = np.array(features).reshape(1, -1)
    except Exception as e:
        print(f"[phish_model] Error generating features: {e}")
        return 'Phishing Url', accuracy

    # Make prediction
    try:
        if clf is None:
            print(f"[phish_model] No model available - returning fallback (Phishing)")
            return 'Phishing Url', accuracy

        used_proba = False
        confidence = None
        pred = None
        if hasattr(clf, 'predict_proba'):
            try:
                probs = clf.predict_proba(X_new)[0]
                classes = clf.classes_
                idx = int(np.argmax(probs))
                pred = classes[idx]
                confidence = float(probs[idx]) * 100
                used_proba = True
            except Exception as e:
                print(f"[phish_model] predict_proba failed: {e}")
                pred = clf.predict(X_new)[0]
        else:
            pred = clf.predict(X_new)[0]

        label = 'Phishing Url' if int(pred) == -1 else 'Legitimate Url'

        # If we couldn't get a per-sample confidence, fall back to training accuracy
        if confidence is None:
            try:
                confidence = float(accuracy)
            except:
                confidence = 0.0

        # Clear debug output for terminal
        print(f"[phish_model] Request URL: {url}")
        print(f"[phish_model] Model loaded: {model_loaded}")
        print(f"[phish_model] Used predict_proba: {used_proba}")
        print(f"[phish_model] Prediction: {label}")
        print(f"[phish_model] Confidence: {confidence}%")

        return label, str(confidence)
    except Exception as e:
        print(f"[phish_model] Prediction error: {e}")
        return 'Phishing Url', accuracy

