import pandas as pd
import numpy as np
from datetime import datetime
from dateutil.relativedelta import relativedelta
from app.models import db, HargaPangan, Peramalan

# ============================================================
# FUNGSI-FUNGSI DARI GOOGLE COLAB
# ============================================================
def initialize_components_additive(series, season_length):
    level = np.mean(series[:season_length])
    avg_first = np.mean(series[:season_length])
    avg_second = np.mean(series[season_length:2*season_length])
    trend = (avg_second - avg_first) / season_length
    seasonals = [series[i] - level for i in range(season_length)]
    return level, trend, seasonals

def holt_winters_additive(series, season_length, alpha, beta, gamma):
    level, trend, seasonals = initialize_components_additive(series, season_length)
    results = []

    # Salinan level dan trend untuk memastikan pembaruan hanya terjadi setelah season_length
    current_level = level
    current_trend = trend

    for i in range(len(series)):
        val = series[i]

        # Inisialisasi forecast
        forecast = np.nan

        # Logika pembaruan (smoothing) HANYA terjadi setelah musim pertama (i >= season_length)
        if i >= season_length:
            # 1. Hitung Forecast (menggunakan komponen dari iterasi sebelumnya/saat ini)
            forecast = current_level + current_trend + seasonals[i % season_length]

            # 2. Simpan Level sebelum pembaruan
            prev_level = current_level

            # 3. Pembaruan Level
            current_level = alpha * (val - seasonals[i % season_length]) + (1 - alpha) * (current_level + current_trend)

            # 4. Pembaruan Trend
            current_trend = beta * (current_level - prev_level) + (1 - beta) * current_trend

            # 5. Pembaruan Seasonal
            seasonals[i % season_length] = gamma * (val - current_level) + (1 - gamma) * seasonals[i % season_length]

        # 6. Masukkan Hasil ke dalam DataFrame
        # Gunakan current_level dan current_trend yang diperbarui (atau nilai inisialisasi jika i < season_length)
        # Note: Untuk i < season_length, current_level, current_trend, dan seasonals[i % season_length]
        # akan tetap bernilai hasil inisialisasi.
        results.append([val, current_level, current_trend, seasonals[i % season_length], forecast])

    return pd.DataFrame(results, columns=["Actual", "Level", "Trend", "Seasonal", "Forecast"])

def calc_mape(df):
    actual, forecast = df["Actual"], df["Forecast"]
    actual_filtered = actual[~pd.isna(forecast)]
    forecast_filtered = forecast[~pd.isna(forecast)]
    if actual_filtered.empty:
        return np.nan
    # Menggunakan .loc untuk menghindari SettingWithCopyWarning
    actual_filtered = actual_filtered.copy()
    actual_filtered.loc[actual_filtered == 0] = np.nan
    return np.mean(np.abs((actual_filtered - forecast_filtered) / actual_filtered)) * 100

def grid_search_additive(series, season_length):
    best_mape, best_params, best_df = float("inf"), None, None
    for alpha in np.arange(0.0, 1.1, 0.1):
        for beta in np.arange(0.0, 1.1, 0.1):
            for gamma in np.arange(0.0, 1.1, 0.1):
                # Memastikan batas stabilitas (alpha + beta <= 1)
                if alpha + beta > 1.0001:
                    continue
                df_hw = holt_winters_additive(series, season_length, alpha, beta, gamma)
                mape = calc_mape(df_hw)
                if not np.isnan(mape) and mape < best_mape:
                    best_mape = mape
                    best_params = (alpha, beta, gamma)
                    best_df = df_hw.copy()
    return best_mape, best_params, best_df

def forecast_future_periods(df_trained, season_length, num_periods):
    """
    Memprediksi harga untuk N periode ke depan (misal, 12 bulan).

    Args:
        df_trained (pd.DataFrame): DataFrame hasil pelatihan model.
        season_length (int): Panjang siklus musiman.
        num_periods (int): Jumlah periode yang akan diramalkan.

    Returns:
        pd.Series: Seri peramalan untuk periode masa depan.
    """
    # Ambil state terakhir dari data pelatihan
    last_level = df_trained['Level'].iloc[-1]
    last_trend = df_trained['Trend'].iloc[-1]

    last_seasonals_state = df_trained['Seasonal'].iloc[-season_length:].values

    forecasts = []

    # Iterasi untuk h periode ke depan (h = 1, 2, ..., num_periods)
    for h in range(1, num_periods + 1):

        # Indeks musiman (seasonal index) dalam array 12 nilai (0, 1, ..., 11)
        # Logika: (h - 1) % season_length akan menghasilkan 0, 1, 2, ..., 11, 0, 1, ...
        # Misalnya: h=1 -> (1-1)%12 = 0 (Januari)
        #           h=13 -> (13-1)%12 = 0 (Januari)
        next_seasonal_index = (h - 1) % season_length

        # Nilai Seasonal yang digunakan dari array state terakhir
        # Menggunakan indeks sederhana (0, 1, 2...) pada array 12 nilai
        next_seasonal = last_seasonals_state[next_seasonal_index]

        # Hitung peramalan: L_T + h * T_T + S_{T+h-m}
        forecast_val = last_level + (h * last_trend) + next_seasonal
        forecasts.append(forecast_val)

    return pd.Series(forecasts, name="Forecast")
# ============================================================
# FUNGSI UTAMA UNTUK DIJALANKAN DI FLASK
# ============================================================
def run_holt_winters_forecast(pangan_id):
    try:
        Peramalan.query.filter_by(pangan_id=pangan_id).delete()
        db.session.commit()

        harga_pangan_data = HargaPangan.query.filter_by(pangan_id=pangan_id).order_by(
            HargaPangan.tanggal.asc()
        ).all()

        if not harga_pangan_data or len(harga_pangan_data) < 24:
            return False, 'Tidak ada cukup data historis untuk melakukan peramalan. Diperlukan minimal 24 bulan data.'

        data = [{'tanggal': p.tanggal, 'harga': p.harga} for p in harga_pangan_data]
        df = pd.DataFrame(data)
        df['tanggal'] = pd.to_datetime(df['tanggal'])

        df_monthly = df.groupby(df['tanggal'].dt.to_period('M'))['harga'].mean().reset_index()
        df_monthly['tanggal'] = df_monthly['tanggal'].dt.to_timestamp()
        df_monthly.set_index('tanggal', inplace=True)
        df_monthly = df_monthly.asfreq('MS')

        series_values = df_monthly['harga'].values
        season_length = 12
        mape, best_params, best_df = grid_search_additive(series_values, season_length)

        if best_df is None:
              return False, 'Gagal menemukan parameter terbaik. Pastikan data memiliki pola musiman.'

        best_df.index = df_monthly.index

        # Lakukan peramalan untuk 12 periode ke depan
        num_future_periods = 12
        forecast_values = forecast_future_periods(best_df, season_length, num_future_periods)

        # Tentukan tanggal peramalan
        last_date_historis = best_df.index[-1]
        forecast_dates = [last_date_historis + relativedelta(months=i) for i in range(1, num_future_periods + 1)]

        # Gabungkan hasil historis dan peramalan masa depan ke dalam satu DataFrame
        final_df = best_df.copy()
        for date, val in zip(forecast_dates, forecast_values):
            final_df.loc[date, 'Actual'] = np.nan
            final_df.loc[date, 'Forecast'] = val

        # Simpan semua hasil ke database
        peramalan_list = []
        for index, row in final_df.iterrows():
            peramalan_baru = Peramalan(
                pangan_id=pangan_id,
                # Menggunakan round(..., 3) untuk memastikan nilai harga memiliki 3 desimal
                harga_prediksi=round(row['Forecast'], 3) if pd.notna(row['Forecast']) else None,
                mape=round(mape, 2), # Menyimpan MAPE sebagai float
                tanggal_prediksi=index.date(),
                created_at=datetime.utcnow()
            )
            peramalan_list.append(peramalan_baru)

        db.session.add_all(peramalan_list)
        db.session.commit()

        return True, 'Peramalan berhasil dijalankan!'

    except Exception as e:
        db.session.rollback()
        # Tambahkan f-string untuk mendapatkan detail error
        return False, f'Gagal melakukan peramalan: {e}'
