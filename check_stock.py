import os
import requests
from playwright.sync_api import sync_playwright

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
PRODUCT_URL = "https://m.smartstore.naver.com/smartbrewery/products/12215825133?site_preference=device"


def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": message}, timeout=10)


def check_stock():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
            ),
            locale="ko-KR",
            timezone_id="Asia/Seoul",
        )
        page = context.new_page()
        # 봇 탐지 속성 숨기기
        page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        try:
            response = page.goto(PRODUCT_URL, wait_until="domcontentloaded", timeout=30000)
            status_code = response.status if response else "NONE"
            print(f"HTTP 상태 코드: {status_code}")

            page.wait_for_timeout(3000)
            title = page.title()
            body_text = page.inner_text("body")
            print(f"페이지 제목: {title}")

            if status_code != 200 or "접속이 불가" in body_text or "보안문자" in body_text:
                print("상태: BLOCKED (네이버 차단 감지)")
                print(f"내용 일부: {body_text[:150]}")
                return

            sold_out_signs = ["품절", "일시품절", "판매중지", "구매하실 수 없는"]
            is_sold_out = any(sign in body_text for sign in sold_out_signs)
            can_buy = "구매하기" in body_text

            if can_buy and not is_sold_out:
                print("상태: IN_STOCK (재입고 감지! 텔레그램 발송)")
                msg = (
                    "🚨 [재입고 알림] 마한오크46 구매 가능!\n"
                    f"바로가기: {PRODUCT_URL}"
                )
                send_telegram(msg)
            elif is_sold_out:
                print("상태: SOLD_OUT (품절)")
            else:
                print("상태: UNKNOWN")
                print(f"내용 일부: {body_text[:200]}")

        except Exception as e:
            print(f"오류 발생: {e}")
        finally:
            browser.close()


if __name__ == "__main__":
    check_stock()
