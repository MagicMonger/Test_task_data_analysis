logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('parser.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class Config:
    BASE_SEARCH_URL = "https://bo.nalog.gov.ru/advanced-search/organizations"
    BASE_FINANCE_URL = "https://bo.nalog.gov.ru/nbo/organizations/financial-results"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "*/*",
        "Content-Type": "application/json",
    }
    TARGET_ORGS = 200
    PAGE_SIZE = 20
    MAX_PAGES = 10
    MIN_DELAY = 1.0
    MAX_DELAY = 2.0

class APIManager:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(Config.HEADERS)

    def search_organizations(self, okved="73", year="2024", pages=10):
        logger.info(f"[ПОИСК] Поиск организаций (ОКВЭД {okved}, год {year})")
        organizations = []
        for page in range(pages):
            try:
                params = {"okved": okved, "period": year, "page": page, "size": Config.PAGE_SIZE}
                time.sleep(random.uniform(Config.MIN_DELAY, Config.MAX_DELAY))
                resp = self.session.get(Config.BASE_SEARCH_URL, params=params, timeout=30)
                if resp.status_code != 200:
                    logger.warning(f"[ВНИМАНИЕ] Ошибка страницы {page+1}: {resp.status_code}")
                    continue
                data = resp.json().get("content", [])
                for org in data:
                    org_entry = {
                        "id": str(org.get("id")),
                        "name": org.get("shortName") or org.get("name"),
                        "inn": org.get("inn"),
                        "ogrn": org.get("ogrn"),
                        "okved": re.sub(r'<[^>]+>', '', org.get("okved2", "")).strip(),
                        "api_revenue": org.get("bfo", {}).get("gainSum"),
                        "financial_year": org.get("bfo", {}).get("period"),
                        "link": f"https://bo.nalog.gov.ru/organizations-card/{org.get('id')}"
                    }
                    organizations.append(org_entry)
                if len(organizations) >= Config.TARGET_ORGS:
                    break
            except Exception as e:
                logger.error(f"[ОШИБКА] Страница {page+1}: {str(e)}")
        logger.info(f"[СТАТ] Всего организаций собрано: {len(organizations)}")
        return organizations[:Config.TARGET_ORGS]

    def enrich_organizations_with_finance(self, organizations, year="2024"):
        logger.info("[ФИНАНСЫ] Добавляем финансовые данные через API...")
        for i, org in enumerate(organizations):
            try:
                if not org.get("id"):
                    continue
                time.sleep(random.uniform(0.5, 1.0))
                resp = self.session.get(Config.BASE_FINANCE_URL, params={"id": org["id"], "period": year}, timeout=20)
                if resp.status_code == 200:
                    data = resp.json()
                    org["additional_revenue"] = data.get("revenue") or data.get("gainSum") or data.get("income")
                else:
                    org["additional_revenue"] = None
            except Exception as e:
                org["additional_revenue"] = None
        for org in organizations:
            org["revenue"] = org.get("additional_revenue") or org.get("api_revenue")
        logger.info("[УСПЕХ] Финансовые данные добавлены")
        return organizations

class MainProcessor:
    def __init__(self):
        self.api_manager = APIManager()

    def run_pipeline(self, okved="73", year="2024", pages=10):
        organizations = self.api_manager.search_organizations(okved=okved, year=year, pages=pages)
        if not organizations:
            logger.error("[ОШИБКА] Нет организаций для обработки")
            return None
        organizations = self.api_manager.enrich_organizations_with_finance(organizations, year=year)
        self.save_results(organizations)
        return organizations

    def save_results(self, organizations):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        df = pd.DataFrame(organizations)
        df.to_csv(f"organizations_{timestamp}.csv", index=False, encoding="utf-8-sig")
        df.to_excel(f"organizations_{timestamp}.xlsx", index=False)
        with open(f"organizations_{timestamp}.json", "w", encoding="utf-8") as f:
            json.dump(organizations, f, ensure_ascii=False, indent=2)
        logger.info(f"[СОХРАНЕНИЕ] Файлы CSV, Excel и JSON сохранены")

def main():
    processor = MainProcessor()
    organizations = processor.run_pipeline(okved="73", year="2024", pages=Config.MAX_PAGES)
    if organizations:
        df = pd.DataFrame(organizations)
        print(df[["inn", "name", "revenue"]].head(10))

if __name__ == "__main__":
    main()
