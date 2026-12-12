#!/usr/bin/env python3
"""dandan-pwa-demo 실제 작동 검증 + 스크린샷 (2026-12-12)"""
import sys, json, time
from playwright.sync_api import sync_playwright

URL = "https://dandankong95.github.io/dandan-pwa-demo/"
OUT = "downloads"
ok_all = True

def check(label, got, want):
    global ok_all
    good = (got == want)
    ok_all = ok_all and good
    print(("PASS " if good else "FAIL ") + label + f": got={got!r} want={want!r}")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2,
                        is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console." + m.type + ": " + m.text) if m.type in ("error",) else None)
    pg.goto(URL, wait_until="networkidle")
    time.sleep(0.6)

    # --- 기본 상태
    check("첫 화면 총액", pg.inner_text("#dockValue"), "45,000원")
    check("가로 스크롤 없음(375)", pg.evaluate("document.documentElement.scrollWidth"), 375)

    # --- 뷰티: 메뉴 2개 + 아트 + 제거 + 원장
    pg.get_by_role("button", name="젤 네일 프렌치").click()
    check("메뉴 2개 총액", pg.inner_text("#dockValue"), "100,000원")
    pg.locator('button.tg:has-text("큐빅 아트")').click()
    pg.locator('button.tg:has-text("그라데이션")').click()
    check("아트 2개 총액", pg.inner_text("#dockValue"), "118,000원")
    pg.locator('button.tg:has-text("젤 제거")').click()
    pg.locator('button.pill:has-text("원장 지정")').click()
    check("제거+원장 총액", pg.inner_text("#dockValue"), "138,000원")
    # 소요: 70+85+15+20+30+20 = 240분 = 4시간
    check("소요시간 표시", "4시간" in pg.inner_text("#dockSub"), True)

    # --- 예약 슬롯 선택 (14:00 → 18:00 종료)
    pg.get_by_role("button", name="14:00", exact=True).click()
    tag = pg.inner_text("#beautySum")
    check("예약 시간 태그", "14:00 ~ 18:00" in tag, True)
    check("종료 시각 소요", "4시간" in tag, True)

    # 마감 슬롯 비활성 확인
    check("마감 슬롯 disabled", pg.get_by_role("button", name="12:00 마감").is_disabled(), True)

    # 영업 종료 초과 경고: 19:30 선택 시도 → 마감 아님(19:30은 가능) → 19:30+240 = 23:30 → 경고
    pg.get_by_role("button", name="19:30", exact=True).click()
    check("영업종료 경고 노출", "영업 종료" in pg.inner_text("#beautySum"), True)
    pg.get_by_role("button", name="14:00", exact=True).click()

    # 복사 동작 (headless 클립보드는 제한적 → 토스트로 확인)
    pg.click("#beautyCopy")
    time.sleep(0.4)
    check("복사 토스트", "복사" in pg.inner_text("#toast"), True)

    pg.screenshot(path=f"{OUT}/PWA데모_모바일_뷰티_2026-12-12.png", full_page=True)

    # --- 공방 탭
    pg.get_by_role("tab", name="공방 주문·견적").click()
    time.sleep(0.5)
    check("공방 기본 총액(캔들1+택배)", pg.inner_text("#dockValue"), "15,000원")

    def plus(name):
        pg.locator(f'.item:has-text("{name}") button[data-act="plus"]').click()

    plus("소이 캔들 200g")            # 캔들 2
    plus("룸 디퓨저 150ml")           # 디퓨저 1 → 3개
    check("3개 합계", pg.inner_text("#dockValue"), "45,000원")
    plus("수제 비누 3구 세트")
    plus("수제 비누 3구 세트")        # 5개 → 10% 할인
    # 24,000+18,000+12,000 = 54,000 / 할인 5,400 / 택배 3,000 = 51,600
    check("5개 할인 합계", pg.inner_text("#dockValue"), "51,600원")
    check("할인 문구", "10% 할인" in pg.inner_text("#shopSum"), True)

    pg.locator('button.pill:has-text("프리미엄 포장")').click()
    pg.locator('button.pill:has-text("매장 픽업")').click()
    pg.locator('button.tg:has-text("이름 각인")').click()
    # 54,000 - 5,400 + 3,500 + 0 + 3,000 = 55,100
    check("포장+각인+픽업 합계", pg.inner_text("#dockValue"), "55,100원")
    check("제작일 표시", "약 3일" in pg.inner_text("#shopSum"), True)
    pg.screenshot(path=f"{OUT}/PWA데모_모바일_공방_2026-12-12.png", full_page=True)

    # --- 크리에이터 탭
    pg.get_by_role("tab", name="클래스 안내").click()
    time.sleep(0.5)
    check("크리에이터 하단바", pg.inner_text("#dockValue"), "3회 · 잔여 7석")
    pg.get_by_role("button", name="크리스마스 캔들 클래스").first.click()
    time.sleep(0.3)
    check("아코디언 열림", "드라이플라워 토퍼" in pg.inner_text("#classList"), True)
    pg.get_by_role("button", name="수강 후기").first.click() if pg.get_by_role("button", name="수강 후기").count() else None
    # 샘플 링크 토스트
    pg.get_by_role("button", name="인스타그램").click()
    time.sleep(0.4)
    check("샘플 링크 토스트", "샘플" in pg.inner_text("#toast"), True)
    check("가로 스크롤 없음(크리에이터)", pg.evaluate("document.documentElement.scrollWidth"), 375)
    pg.screenshot(path=f"{OUT}/PWA데모_모바일_클래스_2026-12-12.png", full_page=True)

    # --- CTA 링크 확인
    href = pg.get_attribute("#kmongBtn", "href")
    check("크몽 CTA 링크", href, "https://kmong.com")

    # --- 데스크톱
    pg2 = ctx.new_page()
    pg2.set_viewport_size({"width": 1280, "height": 900})
    pg2.goto(URL, wait_until="networkidle")
    time.sleep(0.5)
    check("데스크톱 가로 스크롤 없음", pg2.evaluate("document.documentElement.scrollWidth <= 1280"), True)
    pg2.screenshot(path=f"{OUT}/PWA데모_데스크톱_2026-12-12.png", full_page=False)

    # --- PWA manifest / sw
    man = pg2.evaluate("fetch('manifest.json').then(r=>r.status)")
    check("manifest.json 200", man, 200)
    sw = pg2.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)")
    print("service worker registrations:", sw)

    print("JS errors:", errs)
    b.close()

print("ALL PASS" if ok_all else "SOME FAILED")
sys.exit(0 if ok_all else 1)
