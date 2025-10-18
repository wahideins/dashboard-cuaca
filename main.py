from flask import Flask, render_template, jsonify
import pandas as pd

app = Flask(__name__)

def get_dataset():
    try:
        dataset = pd.read_excel('iklim-01-10-2025.xlsx')
        dataset = dataset.rename(columns={
            'TANGGAL': 'Tanggal',
            'TN': 'Temperatur Minimum',
            'TX': 'Temperatur Maksimum',
            'TAVG': 'Temperatur Rata Rata',
            'RH_AVG': 'Kelembapan Rata Rata',
            'RR': 'Curah Hujan',
            'SS': 'Lama Penyinaran Matahari',
            'FF_X': 'Kecepatan Angin Maksimum',
            'DDD_X': 'Arah Angin saat Kecepatan Maksimum',
            'FF_AVG': 'Kecepatan Angin Rata Rata',
            'DDD_CAR': 'Arah Angin Terbanyak'
        })

        # ✅ Pastikan kolom tanggal valid
        dataset['Tanggal'] = pd.to_datetime(dataset['Tanggal'], errors='coerce')
        dataset = dataset.dropna(subset=['Tanggal'])
        dataset = dataset.sort_values('Tanggal').reset_index(drop=True)

        # ✅ Bersihkan nilai ekstrem
        numeric_cols = dataset.select_dtypes(include=['float64', 'int64']).columns
        for col in numeric_cols:
            dataset[col] = dataset[col].replace(9999, 0)
            mean_value = dataset.loc[dataset[col] != 8888, col].mean()
            dataset[col] = dataset[col].replace(8888, mean_value)

        # ✅ Tambahkan kolom minggu berbasis tanggal
        dataset['Minggu'] = dataset['Tanggal'].dt.isocalendar().week

        # Hitung rata-rata per minggu
        mingguan = dataset.groupby('Minggu').agg({
            'Tanggal': 'first',
            'Temperatur Minimum': 'mean',
            'Temperatur Maksimum': 'mean',
            'Temperatur Rata Rata': 'mean',
            'Kelembapan Rata Rata': 'mean',
            'Curah Hujan': 'mean',
            'Arah Angin Terbanyak': lambda x: x.mode().iloc[0] if not x.mode().empty else None
        }).reset_index()

        # ======= Tentukan kategori cuaca =======
        def kategori_cuaca(row):
            if row['Curah Hujan'] > 50:
                return 'Hujan'
            elif row['Kelembapan Rata Rata'] > 80:
                return 'Lembap'
            elif row['Temperatur Rata Rata'] > 30:
                return 'Panas'
            else:
                return 'Normal'

        mingguan['Kategori Cuaca'] = mingguan.apply(kategori_cuaca, axis=1)

        # ✅ Format tanggal Indonesia
        dataset['Tanggal'] = dataset['Tanggal'].dt.strftime('%d-%m-%Y')
        mingguan['Tanggal'] = pd.to_datetime(mingguan['Tanggal']).dt.strftime('%d-%m-%Y')

        result = {
            'columns': dataset.columns.tolist(),
            'data': dataset.values.tolist(),
            'mingguan': mingguan.to_dict(orient='records')
        }
        return result

    except Exception as e:
        return {'error': str(e)}




@app.route("/")
def dashboard():
    return render_template('dashboard.html', dataset=get_dataset())

@app.route("/data")
def data():
    return jsonify(get_dataset())

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
