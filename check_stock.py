import os
import requests
from curl_cffi import requests as cffi_requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
PRODUCT_URL = "https://m.smartstore.naver.com/smartbrewery/products/12215825133?site_preference=device"


def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": message}, timeout=10)


def check_stock():
    headers = {
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": "https://m.smartstore.naver.com/",
    }

    try:
        # 크롬 브라우저 지문으로 위장해 접속
        res = cffi_requests.get(
            PRODUCT_URL,
            headers=headers,
            impersonate="chrome",
            timeout=15,
        )
        print(f"HTTP 상태 코드: {res.status_code}")

        if res.status_code != 200:
            print("네이버 접속 제한 또는 오류 발생 (상태 코드 확인 필요)")
            return

        html = res.text

        # 차단/보안문자 여부 확인
        if "현재 서비스 접속이 불가" in html or "보안문자" in html:
            print("상태: BLOCKED (네이버 봇 차단 감지)")
            return

        # 네이버 스마트스토어 상품 상태 키워드 확인
        # 품절일 때는 보통 OUTOFSTOCK / 품절 / 일시품절 / 구매하실 수 없는 등이 포함됨
        sold_out_signs = ["OUTOFSTOCK", "SUSPENSION", "일시품절", "이 상품은 현재 구매하실 수 없는"]
        is_sold_out = any(sign in html for sign in sold_out_signs)
        is_on_sale = '"saleStatus":"SALE"' in html or "구매하기" in html

        if is_on_sale and not is_sold_out:
            print("상태: IN_STOCK (재입고 감지! 텔레그램 발송)")
            msg = (
                "🚨 [재입고 알림] 마한오크46 구매 가능!\n"
                f"바로가기: {PRODUCT_URL}"
            )
            send_telegram(msg)
        elif is_sold_out:
            print("상태: SOLD_OUT (품절)")
        else:
            print("상태: UNKNOWN (성인인증 또는 페이지 구조 확인 필요)")

    except Exception as e:
        print(f"오류 발생: {e}")


if __name__ == "__main__":
    check_stock()
