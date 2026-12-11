import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

DISHES_DATA = [
    {
        "slug": "lomo-saltado-brasas",
        "name_es": "Lomo Saltado a las Brasas",
        "name_en": "Flame-Grilled Lomo Saltado",
        "category_es": "Platos de Fondo",
        "category_en": "Main Courses",
        "price": "S/ 54.00",
        "prep_time": "20 min",
        "servings": "1 persona (420 g)",
        "pairing": "Malbec Reserva o Chicha Morada Artesanal",
        "spice_level": "Suave / Personalizable",
        "summary_es": "Trozos de lomo fino sellados al wok con cebolla morada, tomate ahumado, papas amarillas crocantes y arroz con choclo.",
        "summary_en": "Tenderloin strips seared in a blazing wok with red onion, smoky tomatoes, crispy yellow potatoes, and corn rice.",
        "description_es": "Nuestro clásico emblema preparado con lomo fino madurado, flambeado con pisco quebranta y salsa de soya artesanal. Servido con papas nativas doradas al romero y arroz graneado.",
        "description_en": "Our signature classic crafted with aged beef tenderloin, flambéed with Quebranta pisco and artisanal soy reduction. Served with rosemary golden native potatoes and fluffy rice.",
        "available_days": [1, 2, 3, 4, 5, 6, 7],
        "special_days": [5, 6, 7],
        "image": "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=1000&q=85",
    },
    {
        "slug": "ceviche-carretillero-clasico",
        "name_es": "Ceviche Clásico de Pesca del Día",
        "name_en": "Classic Catch-of-the-Day Ceviche",
        "category_es": "Entradas Frías",
        "category_en": "Cold Starters",
        "price": "S/ 46.00",
        "prep_time": "12 min",
        "servings": "1 persona (360 g)",
        "pairing": "Sauvignon Blanc Frío o Pisco Sour Catedral",
        "spice_level": "Ají Limo Medio",
        "summary_es": "Cubos frescos de lenguado marinados al momento en leche de tigre cítrica, camote glaseado, choclo serrano y cancha chulpi.",
        "summary_en": "Fresh flounder cubes cured to order in citrus tiger's milk, glazed sweet potato, Andean corn, and toasted chulpi corn.",
        "description_es": "Pesca artesanal recibida cada mañana. Preparado al instante con limón sutil recién exprimido, cilantro fresco, cebolla en pluma y un toque de ají limo aromático.",
        "description_en": "Artisanal catch delivered every morning. Prepared to order with freshly squeezed key lime, fresh cilantro, julienned red onion, and aromatic ají limo chili.",
        "available_days": [2, 3, 4, 5, 6, 7],
        "special_days": [6, 7],
        "image": "https://images.unsplash.com/photo-1535399831218-d5bd36d1a6b3?auto=format&fit=crop&w=1000&q=85",
    },
    {
        "slug": "arroz-con-pato-norteno",
        "name_es": "Arroz con Pato a la Norteña",
        "name_en": "Northern-Style Duck & Cilantro Rice",
        "category_es": "Especialidades Criollas",
        "category_en": "Creole Specialties",
        "price": "S/ 62.00",
        "prep_time": "25 min",
        "servings": "1 persona (480 g)",
        "pairing": "Cerveza Artesanal Roja o Syrah",
        "spice_level": "Suave Aromático",
        "summary_es": "Magret y pierna de pato confitados lentamente sobre arroz cremoso de cilantro, cerveza negra, loche y salsa criolla.",
        "summary_en": "Slow-confit duck leg and breast served over creamy cilantro and dark beer rice with loche squash and criolla relish.",
        "description_es": "Receta tradicional del norte del país cocinada en olla de barro con zapallo loche, chicha de jora y culantro fresco, coronada con piel crocante de pato.",
        "description_en": "Traditional northern recipe slow-cooked in clay pots with loche squash, chicha de jora, and fresh cilantro, topped with crispy duck skin.",
        "available_days": [4, 5, 6, 7],
        "special_days": [6, 7],
        "image": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=1000&q=85",
    },
    {
        "slug": "suspiro-limeno-cacao",
        "name_es": "Suspiro Limeño & Cacao Amazónico",
        "name_en": "Limeño Caramel & Amazonian Cacao",
        "category_es": "Postres de Autor",
        "category_en": "Signature Desserts",
        "price": "S/ 26.00",
        "prep_time": "10 min",
        "servings": "1 copa (220 g)",
        "pairing": "Café Espresso de Altura o Oporto",
        "spice_level": "Dulce Equilibrado",
        "summary_es": "Manjar blanco de yemas aromatizado con vainilla natural, merengue al oporto flameado y virutas de cacao 70%.",
        "summary_en": "Silky egg-yolk dulce de leche infused with natural vanilla, torched port meringue, and 70% dark cacao shavings.",
        "description_es": "Elaborado diariamente a fuego lento con leche fresca de establo y coronado con merengue italiano de oporto añejo y nibs de cacao orgánico.",
        "description_en": "Slow-simmered daily using fresh farm milk and crowned with aged port Italian meringue and organic cacao nibs.",
        "available_days": [1, 2, 3, 4, 5, 6, 7],
        "special_days": [5, 6, 7],
        "image": "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=1000&q=85",
    },
]

DAYS_INFO = [
    {"num": 1, "es": "Lunes", "en": "Monday", "short_es": "Lun", "short_en": "Mon"},
    {"num": 2, "es": "Martes", "en": "Tuesday", "short_es": "Mar", "short_en": "Tue"},
    {"num": 3, "es": "Miércoles", "en": "Wednesday", "short_es": "Mié", "short_en": "Wed"},
    {"num": 4, "es": "Jueves", "en": "Thursday", "short_es": "Jue", "short_en": "Thu"},
    {"num": 5, "es": "Viernes", "en": "Friday", "short_es": "Vie", "short_en": "Fri"},
    {"num": 6, "es": "Sábado", "en": "Saturday", "short_es": "Sáb", "short_en": "Sat"},
    {"num": 7, "es": "Domingo", "en": "Sunday", "short_es": "Dom", "short_en": "Sun"},
]


def _parse_days(days_str):
    if not days_str:
        return []
    return [int(x) for x in str(days_str).split(",") if x.strip().isdigit()]


def get_db_dishes():
    try:
        conn = pymysql.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", 3306)),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME", "brasa_tierra_db"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM dishes ORDER BY id DESC")
                rows = cursor.fetchall()
                parsed = []
                for r in rows:
                    r["available_days"] = _parse_days(r.get("available_days"))
                    r["special_days"] = _parse_days(r.get("special_days"))
                    parsed.append(r)
                return parsed
        finally:
            conn.close()
    except Exception:
        return None


def get_all_dishes():
    """Lee 100% desde Amazon RDS para reflejar altas, ediciones y eliminaciones; usa DISHES_DATA solo si RDS no responde."""
    db_dishes = get_db_dishes()
    if db_dishes is not None:
        return db_dishes
    return DISHES_DATA


def get_dish_by_slug(slug):
    for item in get_all_dishes():
        if item["slug"] == slug:
            return item
    return None


def get_days_catalog():
    return DAYS_INFO