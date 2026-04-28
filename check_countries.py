with open('parser.py', 'r', encoding='utf-8') as f:
    content = f.read()

countries = [
    'Argentina', 'Bangladesh', 'Belgium', "Burkina Faso", 'Canada',
    'Chile', 'Colombia', "Côte d'Ivoire", 'Czech Republic', 'Ecuador',
    'Egypt', 'Finland', 'France', 'Germany', 'Ghana', 'Greece',
    'India', 'Ireland', 'Italy', 'Kenya', 'Latvia', 'Lithuania',
    'Luxembourg', 'Malaysia', 'Mexico', 'Netherlands', 'Nigeria',
    'Pakistan', 'Peru', 'Philippines', 'Poland', 'Portugal',
    'Senegal', 'Singapore', 'Slovakia', 'Slovenia', 'Spain',
    'Turkey', 'United Kingdom'
]

print("Проверка стран в маппинге:\n")
for country in countries:
    if country in content:
        print(f"✓ {country}")
    else:
        print(f"✗ {country} - ОТСУТСТВУЕТ!")
