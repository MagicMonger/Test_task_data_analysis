df = pd.read_csv('companies.csv')
df.info()

df = df.fillna(0)
df = df.drop(['api_revenue', 'link', 'additional_revenue'], axis=1)
df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
df['revenue'] = df['revenue'].apply(lambda x: x * 1000 if pd.notnull(x) else x)

rename_dict = {
    'financial_year': 'revenue_year',
}
df = df.rename(columns=rename_dict)

OKVED_SEGMENT_MAP = {
    "73": "Деятельность рекламная и исследование конъюнктуры рынка",
    "73.1": "Деятельность рекламная",
    "73.11": "Деятельность рекламных агентств",
    "73.11.1": "Реклама соцсетей",
    "73.11.9": "Рекламные агентства (прочие)",
    "73.12": "Представление в СМИ",
    "73.2": "Исследование конъюнктуры рынка и изучение мнения",
    "73.20": "Исследование рынка и мнения",
    "73.20.1": "Исследование рынка",
    "73.20.2": "Изучение общественного мнения"
}

def get_segment_tag(okved):
    okved = okved.strip()
    return OKVED_SEGMENT_MAP.get(okved, "UNKNOWN")
    
df["segment_tag"] = df["okved"].apply(get_segment_tag)
df['Страна'] = 'Россия'
df['source'] = 'bo.nalog.gov.ru'
df

sorted_200m = df.query('revenue > 200000000')
sorted_200m.sort_values(by='revenue', ascending=False)