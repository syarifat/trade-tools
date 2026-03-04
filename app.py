import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import os

# Konfigurasi Halaman (Harus di paling atas)
st.set_page_config(page_title="Ultimate Trading Scanner", page_icon="📈", layout="wide")

FILE_WATCHLIST = 'watchlist.txt'

# ==========================================
# FUNGSI MANAJEMEN WATCHLIST
# ==========================================
def load_watchlist():
    if not os.path.exists(FILE_WATCHLIST):
        default_saham = ['BBRI.JK', 'BMRI.JK', 'AMMN.JK', 'GOTO.JK', 'TLKM.JK']
        save_watchlist(default_saham)
        return default_saham
    with open(FILE_WATCHLIST, 'r') as f:
        saham = [line.strip() for line in f if line.strip()]
    return saham

def save_watchlist(saham_list):
    with open(FILE_WATCHLIST, 'w') as f:
        for s in saham_list:
            f.write(s + '\n')

# Ambil data awal
if 'watchlist' not in st.session_state:
    st.session_state.watchlist = load_watchlist()

# ==========================================
# TAMPILAN SIDEBAR (MENU NAVIGASI)
# ==========================================
st.sidebar.title("🛠️ Menu Navigasi")
menu = st.sidebar.radio(
    "Pilih Mode Scanner:",
    ["📊 Daily Quant (Swing)", "🚀 Hourly Radar (Intraday)", "🔍 Kelola Watchlist"]
)
st.sidebar.markdown("---")
st.sidebar.info(f"Total Saham di Watchlist: **{len(st.session_state.watchlist)}**")

# ==========================================
# HALAMAN 3: KELOLA WATCHLIST
# ==========================================
if menu == "🔍 Kelola Watchlist":
    st.title("🔍 Kelola Watchlist Saham")
    st.markdown("Cari saham menggunakan API global Yahoo Finance dan kelola daftar pantauan Anda.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Tambah Saham Baru")
        keyword = st.text_input("Masukkan nama perusahaan atau kode (misal: BCA, Telkom, AAPL):")
        if st.button("Cari di Yahoo Finance"):
            if keyword:
                with st.spinner("Mencari..."):
                    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={keyword}"
                    headers = {'User-Agent': 'Mozilla/5.0'}
                    try:
                        response = requests.get(url, headers=headers)
                        data = response.json()
                        quotes = data.get('quotes', [])
                        
                        hasil_pencarian = []
                        for quote in quotes:
                            if quote.get('quoteType') in ['EQUITY', 'ETF']:
                                symbol = quote.get('symbol', 'N/A')
                                shortname = quote.get('shortname', 'N/A')
                                exch = quote.get('exchDisp', 'N/A')
                                hasil_pencarian.append(f"{symbol} - {shortname} ({exch})")
                        
                        st.session_state.search_results = hasil_pencarian
                    except Exception as e:
                        st.error(f"Gagal mengambil data: {e}")
            else:
                st.warning("Masukkan kata kunci terlebih dahulu!")

        if 'search_results' in st.session_state and st.session_state.search_results:
            st.success(f"Ditemukan {len(st.session_state.search_results)} hasil:")
            pilihan_tambah = st.selectbox("Pilih saham yang ingin ditambahkan:", st.session_state.search_results)
            if st.button("➕ Tambahkan ke Watchlist"):
                kode_saham = pilihan_tambah.split(" - ")[0] # Ambil kodenya saja
                if kode_saham not in st.session_state.watchlist:
                    st.session_state.watchlist.append(kode_saham)
                    save_watchlist(st.session_state.watchlist)
                    st.success(f"{kode_saham} berhasil ditambahkan!")
                    st.rerun() # Refresh halaman
                else:
                    st.warning(f"{kode_saham} sudah ada di Watchlist.")

    with col2:
        st.subheader("Daftar Watchlist Saat Ini")
        df_watch = pd.DataFrame(st.session_state.watchlist, columns=["Kode Saham"])
        st.dataframe(df_watch, use_container_width=True)
        
        st.markdown("---")
        st.subheader("Hapus Saham")
        pilihan_hapus = st.selectbox("Pilih saham yang ingin dihapus:", st.session_state.watchlist)
        if st.button("🗑️ Hapus dari Watchlist"):
            st.session_state.watchlist.remove(pilihan_hapus)
            save_watchlist(st.session_state.watchlist)
            st.success(f"{pilihan_hapus} berhasil dihapus!")
            st.rerun()

# ==========================================
# HALAMAN 1: DAILY QUANT SCANNER
# ==========================================
elif menu == "📊 Daily Quant (Swing)":
    st.title("📊 Daily Quant Trading Engine")
    st.markdown("Menganalisis Tren Harian menggunakan **MACD**, **Bollinger Bands**, dan **ATR**.")
    
    if len(st.session_state.watchlist) == 0:
        st.warning("Watchlist Anda kosong. Silakan ke menu 'Kelola Watchlist' untuk menambahkan saham.")
    else:
        if st.button("🚀 Jalankan Daily Scanner Sekarang", type="primary"):
            progress_bar = st.progress(0)
            rekomendasi = []
            
            for i, ticker in enumerate(st.session_state.watchlist):
                try:
                    saham = yf.Ticker(ticker)
                    hist = saham.history(period="3mo")

                    if len(hist) >= 30:
                        close = hist['Close']
                        # Indikator
                        ema12 = close.ewm(span=12, adjust=False).mean()
                        ema26 = close.ewm(span=26, adjust=False).mean()
                        hist['MACD'] = ema12 - ema26
                        hist['Signal_Line'] = hist['MACD'].ewm(span=9, adjust=False).mean()
                        hist['MACD_Histogram'] = hist['MACD'] - hist['Signal_Line']

                        hist['SMA20'] = close.rolling(window=20).mean()
                        hist['StdDev'] = close.rolling(window=20).std()
                        hist['Lower_BB'] = hist['SMA20'] - (hist['StdDev'] * 2)

                        high_low = hist['High'] - hist['Low']
                        high_close = np.abs(hist['High'] - close.shift())
                        low_close = np.abs(hist['Low'] - close.shift())
                        ranges = pd.concat([high_low, high_close, low_close], axis=1)
                        true_range = np.max(ranges, axis=1)
                        hist['ATR'] = true_range.rolling(14).mean()

                        # Data Hari Ini
                        hari_ini = hist.iloc[-1]
                        kemarin = hist.iloc[-2]
                        harga_skrg = hari_ini['Close']
                        macd_skrg = hari_ini['MACD']
                        signal_skrg = hari_ini['Signal_Line']
                        hist_skrg = hari_ini['MACD_Histogram']
                        hist_kemarin = kemarin['MACD_Histogram']
                        atr_skrg = hari_ini['ATR']
                        lower_bb = hari_ini['Lower_BB']
                        sma20 = hari_ini['SMA20']

                        vol_skrg = hari_ini['Volume']
                        vol_kemarin = kemarin['Volume'] if kemarin['Volume'] > 0 else 1
                        rasio_vol = vol_skrg / vol_kemarin

                        # Manajemen Risiko
                        stop_loss = harga_skrg - (atr_skrg * 1.5)
                        take_profit = harga_skrg + (atr_skrg * 2.0)

                        # Logika
                        status = "⚪ WAIT & SEE"
                        if harga_skrg < sma20 and macd_skrg < signal_skrg:
                            status = "⚫ DOWNTREND KUAT"
                        elif macd_skrg > signal_skrg and hist_skrg > hist_kemarin:
                            if rasio_vol >= 0.8:
                                if harga_skrg <= sma20:
                                    status = "🔥 GOLDEN CROSS BUY!"
                                else:
                                    status = "🟢 UPTREND TERKONFIRMASI"
                        elif harga_skrg <= lower_bb * 1.02 and hist_skrg > hist_kemarin:
                            status = "🟡 SPECULATIVE BUY (Mantul)"

                        rekomendasi.append({
                            'Saham': ticker.replace('.JK', ''),
                            'Harga': int(harga_skrg),
                            'Target (TP)': int(take_profit),
                            'Batas Rugi (SL)': int(stop_loss),
                            'MACD': "Bullish 🐂" if macd_skrg > signal_skrg else "Bearish 🐻",
                            'Status': status
                        })
                except Exception:
                    pass
                
                # Update progress bar
                progress_bar.progress((i + 1) / len(st.session_state.watchlist))
                
            progress_bar.empty() # Hilangkan progress bar setelah selesai
            
            if rekomendasi:
                df = pd.DataFrame(rekomendasi)
                st.success("✅ Analisis Selesai!")
                # Menggunakan st.dataframe agar interaktif
                st.dataframe(df, use_container_width=True)
                
                st.info("**SOP Eksekusi:** '🔥 GOLDEN CROSS BUY!' adalah sinyal paling matang. Angka TP & SL dihitung otomatis berdasarkan volatilitas saham (ATR).")
            else:
                st.error("Gagal menganalisis data atau Watchlist tidak valid.")

# ==========================================
# HALAMAN 2: HOURLY RADAR (MARKET ORDER)
# ==========================================
elif menu == "🚀 Hourly Radar (Intraday)":
    st.title("🚀 Hourly Momentum Radar")
    st.markdown("Cari saham untuk di- **Hajar Kanan (Market Order)** berdasarkan grafik 1 Jam-an.")
    
    target_jam = st.number_input("⏳ Masukkan target waktu hold (dalam jam):", min_value=1, max_value=24, value=2, step=1)
    
    if len(st.session_state.watchlist) == 0:
        st.warning("Watchlist Anda kosong. Silakan ke menu 'Kelola Watchlist' untuk menambahkan saham.")
    else:
        if st.button(f"⚡ Pindai Momentum {target_jam} Jam ke Depan", type="primary"):
            progress_bar = st.progress(0)
            rekomendasi = []

            for i, ticker in enumerate(st.session_state.watchlist):
                try:
                    saham = yf.Ticker(ticker)
                    hist = saham.history(period="1mo", interval="1h")

                    if len(hist) >= 20:
                        hist['EMA5'] = hist['Close'].ewm(span=5, adjust=False).mean()
                        hist['EMA15'] = hist['Close'].ewm(span=15, adjust=False).mean()

                        delta = hist['Close'].diff()
                        up = delta.clip(lower=0)
                        down = -1 * delta.clip(upper=0)
                        ema_up = up.ewm(com=13, adjust=False).mean()
                        ema_down = down.ewm(com=13, adjust=False).mean()
                        rs = ema_up / ema_down
                        hist['RSI'] = 100 - (100 / (1 + rs))

                        sekarang = hist.iloc[-1]
                        kemarin = hist.iloc[-2]
                        
                        harga_skrg = sekarang['Close']
                        ema5_skrg = sekarang['EMA5']
                        ema15_skrg = sekarang['EMA15']
                        rsi_skrg = sekarang['RSI']
                        
                        atr_1h = (hist['High'] - hist['Low']).rolling(14).mean().iloc[-1]
                        estimasi_naik = atr_1h * target_jam * 0.6
                        target_profit = harga_skrg + estimasi_naik
                        stop_loss = harga_skrg - atr_1h

                        status = "Lewati ❌"
                        if ema5_skrg > ema15_skrg and rsi_skrg < 65:
                            if kemarin['EMA5'] <= kemarin['EMA15']:
                                status = "🚀 BARU MULAI NAIK (HAJAR!)"
                            else:
                                status = "📈 SEDANG NAIK (Bisa Ikut)"
                        elif rsi_skrg >= 65:
                            status = "⚠️ RAWAN BANTING (Udah Pucuk)"
                        elif ema5_skrg < ema15_skrg:
                            status = "📉 SEDANG TURUN (Jangan Sentuh)"

                        rekomendasi.append({
                            'Saham': ticker.replace('.JK', ''),
                            'Harga Market': int(harga_skrg),
                            f'Estimasi TP ({target_jam} Jam)': int(target_profit),
                            'Batas Cut Loss': int(stop_loss),
                            'RSI (1H)': int(rsi_skrg),
                            'Status Momentum': status
                        })
                except Exception:
                    pass
                
                progress_bar.progress((i + 1) / len(st.session_state.watchlist))
                
            progress_bar.empty()
            
            if rekomendasi:
                df = pd.DataFrame(rekomendasi)
                st.success("✅ Radar Selesai Dipindai!")
                st.dataframe(df, use_container_width=True)
                
                st.warning("**SOP Market Order:** HANYA masuk ke saham dengan status '🚀 BARU MULAI NAIK (HAJAR!)'. Jangan pernah abaikan batas Cut Loss!")
            else:
                st.error("Gagal menganalisis. Pastikan pasar tidak sedang tutup atau koneksi internet stabil.")