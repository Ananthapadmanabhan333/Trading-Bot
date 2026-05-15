# 1. Import Libraries
import pandas as pd
import numpy as np
import yfinance as yf
from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import LSTM, Dense
from sklearn.metrics import mean_squared_error

# 2. Data Acquisition
# We'll use yfinance to get historical data for a stock (e.g., Apple)
print("Fetching historical stock data for AAPL...")
df = yf.download('AAPL', start='2020-01-01', end='2024-01-01')
print("Data fetched successfully.")
print("\nAvailable columns:", df.columns.to_list())

# We only need the 'Close' price for our prediction
# Note: df['Close'] correctly selects the column regardless of it being a tuple or a string
data = df['Close'].values

# 3. Data Preprocessing for LSTM
# Normalize the data to be between 0 and 1
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data.reshape(-1, 1)) # Correct reshaping for single feature

# Create training data sequences
# The model will use the last 60 days to predict the next day's price
training_data_len = int(len(scaled_data) * 0.8)
train_data = scaled_data[0:training_data_len, :]

x_train = []
y_train = []
for i in range(60, len(train_data)):
    x_train.append(train_data[i-60:i, 0])
    y_train.append(train_data[i, 0])

x_train, y_train = np.array(x_train), np.array(y_train)
# Reshape the data for the LSTM model (samples, timesteps, features)
x_train = np.reshape(x_train, (x_train.shape[0], x_train.shape[1], 1))

# 4. Build the LSTM Model
model = Sequential()
model.add(LSTM(50, return_sequences=True, input_shape=(x_train.shape[1], 1)))
model.add(LSTM(50, return_sequences=False))
model.add(Dense(25))
model.add(Dense(1))

# Compile and train the model
model.compile(optimizer='adam', loss='mean_squared_error')
print("\nTraining the LSTM model...")
model.fit(x_train, y_train, batch_size=1, epochs=1)
print("Model training complete.")

# 5. Create the testing dataset
test_data = scaled_data[training_data_len - 60:, :]
x_test = []
y_test = data[training_data_len:, :]
for i in range(60, len(test_data)):
    x_test.append(test_data[i-60:i, 0])
x_test = np.array(x_test)
x_test = np.reshape(x_test, (x_test.shape[0], x_test.shape[1], 1))

# 6. Make Predictions and Evaluate
predictions = model.predict(x_test)
# Inverse transform the predictions to get actual dollar values
predictions = scaler.inverse_transform(predictions)

# Calculate the Root Mean Squared Error (RMSE) to evaluate performance
rmse = np.sqrt(mean_squared_error(y_test, predictions))
print(f"\nRoot Mean Squared Error (RMSE): {rmse}")

# 7. Basic Backtesting Strategy
# This is a simple 'buy if price goes up' strategy
buy_sell_df = pd.DataFrame(data=y_test, columns=['Actual'])
buy_sell_df['Predicted'] = predictions
buy_sell_df['Signal'] = 0
buy_sell_df.loc[buy_sell_df['Predicted'].shift(-1) > buy_sell_df['Predicted'], 'Signal'] = 1
buy_sell_df.loc[buy_sell_df['Predicted'].shift(-1) < buy_sell_df['Predicted'], 'Signal'] = -1

# Calculate simple returns
buy_sell_df['Return'] = buy_sell_df['Actual'].pct_change() * buy_sell_df['Signal'].shift(1)
total_return = (1 + buy_sell_df['Return']).cumprod().iloc[-1] - 1

print(f"\n--- Basic Trading Strategy Backtest ---")
print(f"Total Return on Test Data: {total_return:.2%}")
model.save("trading_model.h5")
print("\nModel saved successfully as trading_model.h5")