import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv1D, MaxPooling1D, Flatten, Dense, LSTM, Dropout
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.preprocessing.sequence import TimeseriesGenerator

DATASET_PATH = 'your_sequential_data.csv'
SEQUENCE_LENGTH = 10
N_FEATURES = 1
N_EPOCHS = 10
BATCH_SIZE = 32

def load_and_normalize_dataset(filepath):
    """Loads, cleans, normalizes, and splits the sequential dataset."""
    print("Step 1: Loading and Normalizing Dataset...")
    
    data = pd.read_csv(filepath)
    raw_sequence = data.iloc[:, -1].values.reshape(-1, 1)
    
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_sequence = scaler.fit_transform(raw_sequence)
    
    train_size = int(len(scaled_sequence) * 0.8)
    train_sequence = scaled_sequence[:train_size]
    test_sequence = scaled_sequence[train_size:]
    
    train_generator = TimeseriesGenerator(
        train_sequence, train_sequence,
        length=SEQUENCE_LENGTH,
        batch_size=BATCH_SIZE
    )
    test_generator = TimeseriesGenerator(
        test_sequence, test_sequence,
        length=SEQUENCE_LENGTH,
        batch_size=BATCH_SIZE
    )
    
    input_shape = (SEQUENCE_LENGTH, N_FEATURES)
    
    print(f"Dataset ready. Input Shape: {input_shape}")
    return train_generator, test_generator, input_shape

def build_cnn_model(input_shape):
    """Defines a simple 1D CNN model."""
    print("Step 2: Configuring CNN Model...")
    model = Sequential([
        Conv1D(filters=64, kernel_size=2, activation='relu', input_shape=input_shape),
        MaxPooling1D(pool_size=2),
        Flatten(),
        Dense(50, activation='relu'),
        Dense(N_FEATURES)
    ])
    model.compile(optimizer='adam', loss='mse', metrics=['accuracy'])
    return model

def build_rnn_model(input_shape):
    """Defines a simple LSTM (a type of RNN) model."""
    print("Step 3.b: Configuring RNN Model...")
    model = Sequential([
        LSTM(50, activation='relu', input_shape=input_shape),
        Dropout(0.2),
        Dense(N_FEATURES)
    ])
    model.compile(optimizer='adam', loss='mse', metrics=['accuracy'])
    return model

def train_and_evaluate(model, train_gen, test_gen, model_name):
    """Trains the model and evaluates its performance."""
    print(f"\n--- Training {model_name} (P2/P3) ---")
    
    history = model.fit(
        train_gen,
        epochs=N_EPOCHS,
        verbose=1,
        validation_data=test_gen
    )
    
    print(f"\n--- Evaluation {model_name} (P4) ---")
    loss, accuracy = model.evaluate(test_gen, verbose=0)
    print(f"{model_name} Test Loss: {loss:.4f}")
    print(f"{model_name} Test Accuracy: {accuracy:.4f}")
    
    return accuracy

def run_experiment():
    
    try:
        train_gen, test_gen, input_shape = load_and_normalize_dataset(DATASET_PATH)
    except FileNotFoundError:
        print("Warning: Dataset file not found. Creating dummy data for demonstration.")
        dummy_data = np.sin(np.arange(0, 1000) * 0.1).reshape(-1, 1)
        dummy_data = (dummy_data - dummy_data.min()) / (dummy_data.max() - dummy_data.min())
        
        train_size = int(len(dummy_data) * 0.8)
        train_gen = TimeseriesGenerator(dummy_data[:train_size], dummy_data[:train_size], length=SEQUENCE_LENGTH, batch_size=BATCH_SIZE)
        test_gen = TimeseriesGenerator(dummy_data[train_size:], dummy_data[train_size:], length=SEQUENCE_LENGTH, batch_size=BATCH_SIZE)
        input_shape = (SEQUENCE_LENGTH, N_FEATURES)
        
    
    cnn_model = build_cnn_model(input_shape)
    cnn_accuracy = train_and_evaluate(cnn_model, train_gen, test_gen, "CNN")
    
    rnn_model = build_rnn_model(input_shape)
    rnn_accuracy = train_and_evaluate(rnn_model, train_gen, test_gen, "RNN")
    
    
    print("\n" + "="*50)
    print("--- 6. Decision: Is CNN Acc > RNN Acc? (P4) ---")
    print(f"Final CNN Accuracy: {cnn_accuracy:.4f}")
    print(f"Final RNN Accuracy: {rnn_accuracy:.4f}")
    
    if cnn_accuracy > rnn_accuracy:
        gap = cnn_accuracy - rnn_accuracy
        print(f"Decision: YES. CNN (P2) outperformed RNN (P3) by {gap:.4f}.")
    elif rnn_accuracy > cnn_accuracy:
        gap = rnn_accuracy - cnn_accuracy
        print(f"Decision: NO. RNN (P3) outperformed CNN (P2) by {gap:.4f}.")
    else:
        print("Decision: TIE. Both models performed equally.")
    
    print("--- 7. Document Performance Gap (P4) ---")
    print("The comparison results have been printed above.")
    print("="*50)
    
    print("End: Final State")

if __name__ == '__main__':
    run_experiment()