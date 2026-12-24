"""The cities to choose from. The core runs this file when someone looks for one in the settings."""

import json
from dataclasses import dataclass
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class City:
    name: str
    country: str
    zone: str


# The ids are in the settings of users, so never change or remove one.
CITIES = {
    "seoul": City("서울", "대한민국", "Asia/Seoul"),
    "tokyo": City("도쿄", "일본", "Asia/Tokyo"),
    "osaka": City("오사카", "일본", "Asia/Tokyo"),
    "beijing": City("베이징", "중국", "Asia/Shanghai"),
    "shanghai": City("상하이", "중국", "Asia/Shanghai"),
    "hongkong": City("홍콩", "중국", "Asia/Hong_Kong"),
    "taipei": City("타이베이", "대만", "Asia/Taipei"),
    "ulaanbaatar": City("울란바토르", "몽골", "Asia/Ulaanbaatar"),
    "manila": City("마닐라", "필리핀", "Asia/Manila"),
    "cebu": City("세부", "필리핀", "Asia/Manila"),
    "hanoi": City("하노이", "베트남", "Asia/Ho_Chi_Minh"),
    "danang": City("다낭", "베트남", "Asia/Ho_Chi_Minh"),
    "hochiminh": City("호찌민", "베트남", "Asia/Ho_Chi_Minh"),
    "bangkok": City("방콕", "태국", "Asia/Bangkok"),
    "singapore": City("싱가포르", "싱가포르", "Asia/Singapore"),
    "kualalumpur": City("쿠알라룸푸르", "말레이시아", "Asia/Kuala_Lumpur"),
    "jakarta": City("자카르타", "인도네시아", "Asia/Jakarta"),
    "bali": City("발리", "인도네시아", "Asia/Makassar"),
    "yangon": City("양곤", "미얀마", "Asia/Yangon"),
    "dhaka": City("다카", "방글라데시", "Asia/Dhaka"),
    "kathmandu": City("카트만두", "네팔", "Asia/Kathmandu"),
    "newdelhi": City("뉴델리", "인도", "Asia/Kolkata"),
    "mumbai": City("뭄바이", "인도", "Asia/Kolkata"),
    "bengaluru": City("벵갈루루", "인도", "Asia/Kolkata"),
    "karachi": City("카라치", "파키스탄", "Asia/Karachi"),
    "tashkent": City("타슈켄트", "우즈베키스탄", "Asia/Tashkent"),
    "almaty": City("알마티", "카자흐스탄", "Asia/Almaty"),
    "dubai": City("두바이", "아랍에미리트", "Asia/Dubai"),
    "abudhabi": City("아부다비", "아랍에미리트", "Asia/Dubai"),
    "doha": City("도하", "카타르", "Asia/Qatar"),
    "riyadh": City("리야드", "사우디아라비아", "Asia/Riyadh"),
    "tehran": City("테헤란", "이란", "Asia/Tehran"),
    "telaviv": City("텔아비브", "이스라엘", "Asia/Jerusalem"),
    "istanbul": City("이스탄불", "튀르키예", "Europe/Istanbul"),
    "london": City("런던", "영국", "Europe/London"),
    "dublin": City("더블린", "아일랜드", "Europe/Dublin"),
    "lisbon": City("리스본", "포르투갈", "Europe/Lisbon"),
    "madrid": City("마드리드", "스페인", "Europe/Madrid"),
    "barcelona": City("바르셀로나", "스페인", "Europe/Madrid"),
    "paris": City("파리", "프랑스", "Europe/Paris"),
    "brussels": City("브뤼셀", "벨기에", "Europe/Brussels"),
    "amsterdam": City("암스테르담", "네덜란드", "Europe/Amsterdam"),
    "berlin": City("베를린", "독일", "Europe/Berlin"),
    "frankfurt": City("프랑크푸르트", "독일", "Europe/Berlin"),
    "munich": City("뮌헨", "독일", "Europe/Berlin"),
    "zurich": City("취리히", "스위스", "Europe/Zurich"),
    "vienna": City("빈", "오스트리아", "Europe/Vienna"),
    "prague": City("프라하", "체코", "Europe/Prague"),
    "budapest": City("부다페스트", "헝가리", "Europe/Budapest"),
    "warsaw": City("바르샤바", "폴란드", "Europe/Warsaw"),
    "rome": City("로마", "이탈리아", "Europe/Rome"),
    "milan": City("밀라노", "이탈리아", "Europe/Rome"),
    "athens": City("아테네", "그리스", "Europe/Athens"),
    "copenhagen": City("코펜하겐", "덴마크", "Europe/Copenhagen"),
    "oslo": City("오슬로", "노르웨이", "Europe/Oslo"),
    "stockholm": City("스톡홀름", "스웨덴", "Europe/Stockholm"),
    "helsinki": City("헬싱키", "핀란드", "Europe/Helsinki"),
    "reykjavik": City("레이캬비크", "아이슬란드", "Atlantic/Reykjavik"),
    "kyiv": City("키이우", "우크라이나", "Europe/Kyiv"),
    "moscow": City("모스크바", "러시아", "Europe/Moscow"),
    "vladivostok": City("블라디보스토크", "러시아", "Asia/Vladivostok"),
    "cairo": City("카이로", "이집트", "Africa/Cairo"),
    "casablanca": City("카사블랑카", "모로코", "Africa/Casablanca"),
    "lagos": City("라고스", "나이지리아", "Africa/Lagos"),
    "nairobi": City("나이로비", "케냐", "Africa/Nairobi"),
    "johannesburg": City("요하네스버그", "남아프리카공화국", "Africa/Johannesburg"),
    "newyork": City("뉴욕", "미국", "America/New_York"),
    "boston": City("보스턴", "미국", "America/New_York"),
    "washington": City("워싱턴 D.C.", "미국", "America/New_York"),
    "atlanta": City("애틀랜타", "미국", "America/New_York"),
    "miami": City("마이애미", "미국", "America/New_York"),
    "chicago": City("시카고", "미국", "America/Chicago"),
    "dallas": City("댈러스", "미국", "America/Chicago"),
    "houston": City("휴스턴", "미국", "America/Chicago"),
    "denver": City("덴버", "미국", "America/Denver"),
    "phoenix": City("피닉스", "미국", "America/Phoenix"),
    "lasvegas": City("라스베이거스", "미국", "America/Los_Angeles"),
    "losangeles": City("로스앤젤레스", "미국", "America/Los_Angeles"),
    "sanfrancisco": City("샌프란시스코", "미국", "America/Los_Angeles"),
    "seattle": City("시애틀", "미국", "America/Los_Angeles"),
    "anchorage": City("앵커리지", "미국", "America/Anchorage"),
    "honolulu": City("호놀룰루", "미국 하와이", "Pacific/Honolulu"),
    "guam": City("괌", "미국", "Pacific/Guam"),
    "toronto": City("토론토", "캐나다", "America/Toronto"),
    "montreal": City("몬트리올", "캐나다", "America/Toronto"),
    "vancouver": City("밴쿠버", "캐나다", "America/Vancouver"),
    "mexicocity": City("멕시코시티", "멕시코", "America/Mexico_City"),
    "bogota": City("보고타", "콜롬비아", "America/Bogota"),
    "lima": City("리마", "페루", "America/Lima"),
    "santiago": City("산티아고", "칠레", "America/Santiago"),
    "buenosaires": City("부에노스아이레스", "아르헨티나", "America/Argentina/Buenos_Aires"),
    "saopaulo": City("상파울루", "브라질", "America/Sao_Paulo"),
    "sydney": City("시드니", "호주", "Australia/Sydney"),
    "melbourne": City("멜버른", "호주", "Australia/Melbourne"),
    "brisbane": City("브리즈번", "호주", "Australia/Brisbane"),
    "perth": City("퍼스", "호주", "Australia/Perth"),
    "auckland": City("오클랜드", "뉴질랜드", "Pacific/Auckland"),
    "fiji": City("피지", "피지", "Pacific/Fiji"),
}


def find(text):
    """A city by its id or by the name of a time zone, or None. Any text can be saved in the settings."""
    text = text.strip()
    if text in CITIES:
        return CITIES[text]
    try:
        ZoneInfo(text)
    except (KeyError, ValueError, OSError):
        return None
    return City(text.split("/")[-1].replace("_", " "), "", text)


def main():
    for key, city in CITIES.items():
        print(json.dumps({"type": "choice", "const": key, "title": city.name, "description": f"{city.country} · {city.zone}"}))


if __name__ == "__main__":
    main()
