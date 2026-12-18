#!/usr/bin/env python3
"""모바일 청첩장·초대장 데모 검증 + 모바일 스크린샷 (2026-12-18)
사용: python3 test_wedding.py [URL]
"""
import sys, time, os
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/wedding-invite/"
ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "shots")
os.makedirs(SHOTS, exist_ok=True)
ok_all = True


def check(label, got, want=None, cond=None):
    global ok_all
    good = cond if cond is not None else (got == want)
    ok_all = ok_all and bool(good)
    print(("PASS " if good else "FAIL ") + label + f": got={got!r}" + (f" want={want!r}" if want is not None else ""))
    return good


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, locale="ko-KR",
                        permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="networkidle")
    time.sleep(0.8)

    # ---------- 청첩장 모드 ----------
    check("모드 wedding", pg.evaluate("document.body.dataset.mode"), "wedding")
    check("D-day", pg.inner_text("#ddayNum"), "D-155")
    check("갤러리 타일 7개", pg.locator(".tile").count(), 7)
    check("하단 Made by LUNEMOA", pg.locator("footer .made").inner_text().strip(), "Made by LUNEMOA")
    check("가로 스크롤 없음", pg.evaluate("document.documentElement.scrollWidth"), 390)
    check("세로 스크롤 정상", pg.evaluate("document.documentElement.scrollHeight") > 3000, cond=True)

    pg.screenshot(path=os.path.join(SHOTS, "01_cover_wedding.png"))
    pg.screenshot(path=os.path.join(SHOTS, "02_full_wedding.png"), full_page=True)

    # 라이트박스
    pg.locator(".tile").nth(1).click()
    time.sleep(0.35)
    check("라이트박스 열림", pg.evaluate("!document.getElementById('lb').hidden"), cond=True)
    check("라이트박스 캡션", pg.inner_text("#lbCap"), "약속")
    pg.screenshot(path=os.path.join(SHOTS, "03_lightbox.png"))
    pg.click("#lbClose")
    time.sleep(0.25)
    check("라이트박스 닫힘", pg.evaluate("document.getElementById('lb').hidden"), cond=True)

    # 계좌 복사 → 토스트
    pg.evaluate("window.scrollTo(0, document.getElementById('account').offsetTop - 40)")
    time.sleep(0.4)
    pg.locator("[data-acct='0']").click()
    time.sleep(0.45)
    check("계좌 복사 토스트", "계좌번호를 복사했어요" in pg.inner_text("#toast"), cond=True)
    check("토스트 표시", "on" in (pg.get_attribute("#toast", "class") or ""), cond=True)
    pg.screenshot(path=os.path.join(SHOTS, "04_account_toast.png"))

    # 주소 복사
    pg.evaluate("window.scrollTo(0, document.getElementById('map').offsetTop - 40)")
    time.sleep(0.3)
    pg.click("#copyAddr")
    time.sleep(0.4)
    check("주소 복사 토스트", "주소를 복사했어요" in pg.inner_text("#toast"), cond=True)

    # RSVP
    cnt_before = int(pg.inner_text("#guestCount").replace("명", ""))
    pg.evaluate("window.scrollTo(0, document.getElementById('rsvp').offsetTop - 20)")
    time.sleep(0.3)
    pg.fill("#rsvpName", "테스트하객")
    pg.check("input[name='att'][value='참석']")
    pg.select_option("#rsvpCount", "3")
    pg.fill("#rsvpMsg", "데모 확인 중이에요 :)")
    pg.click("#rsvpForm button[type=submit]")
    time.sleep(0.5)
    first = pg.locator("#guestList li").first
    check("방명록 1건 추가", int(pg.inner_text("#guestCount").replace("명", "")), cnt_before + 1)
    check("방명록 이름", "테스트하객" in first.inner_text(), cond=True)
    check("방명록 태그", "참석 3명" in first.inner_text(), cond=True)
    check("RSVP 토스트", "참석 여부를 보냈어요" in pg.inner_text("#toast"), cond=True)
    pg.screenshot(path=os.path.join(SHOTS, "05_rsvp.png"))

    # 빈 이름 검증
    pg.evaluate("document.getElementById('rsvpForm').reset()")
    pg.click("#rsvpForm button[type=submit]")
    time.sleep(0.35)
    check("빈 이름 안내", "성함을 먼저" in pg.inner_text("#toast"), cond=True)

    # BGM
    pg.evaluate("window.scrollTo(0,0)")
    time.sleep(0.2)
    pg.click("#bgmBtn")
    time.sleep(0.6)
    check("BGM 켜짐", pg.get_attribute("#bgmBtn", "aria-pressed"), "true")
    check("BGM 라벨", pg.inner_text("#bgmTxt"), "BGM ON")
    pg.click("#bgmBtn")
    time.sleep(0.4)
    check("BGM 꺼짐", pg.get_attribute("#bgmBtn", "aria-pressed"), "false")

    # ---------- 초대장 모드 ----------
    pg.click("#tabEvent")
    time.sleep(0.8)
    check("모드 event", pg.evaluate("document.body.dataset.mode"), "event")
    check("탭 상태", pg.get_attribute("#tabEvent", "aria-selected"), "true")
    check("D-day 전환", pg.inner_text("#ddayNum"), "D-29")
    check("프로그램 섹션", pg.locator("#program li").count(), 4)
    check("행사 호칭", "참석 여부 알려 주기", pg.inner_text("#rsvp h2"))
    check("가로 스크롤 없음(event)", pg.evaluate("document.documentElement.scrollWidth"), 390)
    pg.screenshot(path=os.path.join(SHOTS, "06_cover_event.png"))
    pg.screenshot(path=os.path.join(SHOTS, "07_full_event.png"), full_page=True)

    # 주문 CTA
    pg.evaluate("window.scrollTo(0, document.getElementById('order').offsetTop - 10)")
    time.sleep(0.4)
    check("패키지 3종", pg.locator(".card").count(), 3)
    check("가격 표기", "19,000" in pg.inner_text(".pkg") and "59,000" in pg.inner_text(".pkg"), cond=True)
    check("크몽 링크", "kmong.com" in pg.get_attribute(".cta-row .btn.primary", "href"), cond=True)
    pg.screenshot(path=os.path.join(SHOTS, "08_order.png"))

    # 다시 청첩장
    pg.click("#tabWedding")
    time.sleep(0.6)
    check("청첩장 복귀", pg.evaluate("document.body.dataset.mode"), "wedding")

    print("콘솔/페이지 에러:", errs if errs else "없음")
    ok_all = ok_all and not errs
    print("RESULT:", "ALL PASS" if ok_all else "FAIL 있음")
    b.close()

sys.exit(0 if ok_all else 1)
