# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python main.py          모든 분류를 요약하고 결과.csv 로 저장
    python main.py 치킨     「치킨」 분류만 찾아 요약하고 결과.csv 로 저장
"""
import csv
import os
import sys

import config

# 어느 폴더에서 실행해도 main.py 가 있는 폴더를 기준으로 파일을 찾는다
폴더 = os.path.dirname(os.path.abspath(__file__))
결과_파일 = "결과.csv"


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다.

    파일이 없으면 빈 목록으로 숨기지 않고 FileNotFoundError 를 그대로 낸다.
    """
    행들 = []
    with open(경로, encoding="utf-8-sig") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다.

    날짜 · 분류 · 수치가 모두 같은 행은 한 번 더 적힌 중복 기록으로 보고
    처음 것 하나만 남긴다.
    """
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0, "중복 행": 0}
    본_행 = set()

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        # 최댓값은 「이하」 — 최댓값과 정확히 같은 값은 유효하다
        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        한_행 = (행[설정["날짜열"]], 분류, 값)
        if 한_행 in 본_행:
            버림["중복 행"] += 1
            continue
        본_행.add(한_행)

        남김.append(한_행)

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]   # [합계, 건수, 최댓값] — 최댓값은 첫 값에서 시작
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 찾기(남김, 찾을_분류):
    """남김에서 분류 이름이 찾을_분류와 같은 행만 골라 돌려준다. 앞뒤 공백은 무시한다."""
    찾을_분류 = 찾을_분류.strip()
    골라낸 = []
    for 날짜, 분류, 값 in 남김:
        if 분류 == 찾을_분류:
            골라낸.append((날짜, 분류, 값))
    return 골라낸


def 내보내기(묶음, 경로):
    """묶기() 결과를 합계가 큰 분류부터 새 CSV 파일로 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["분류", "합계", "건수", "최댓값"])
        for 분류 in sorted(묶음, key=lambda k: -묶음[k][0]):
            합계, 건수, 최댓값 = 묶음[분류]
            쓰기.writerow([분류, 합계, 건수, 최댓값])


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍고, 묶은 결과를 돌려준다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    return 묶음


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(os.path.join(폴더, 설정["파일"]))
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    # 명령에 분류 이름을 적었으면 그 분류만 찾아서 요약한다
    if len(sys.argv) >= 2:
        찾을_분류 = sys.argv[1]
        골라낸 = 찾기(남김, 찾을_분류)
        if len(골라낸) == 0:
            있는_분류 = sorted(set(분류 for 날짜, 분류, 값 in 남김))
            print()
            print("「%s」 분류가 없습니다. 있는 분류: %s" % (찾을_분류.strip(), " · ".join(있는_분류)))
            return
        print()
        print("찾기: 「%s」 %d건" % (찾을_분류.strip(), len(골라낸)))
        남김 = 골라낸

    묶음 = 분석하고_출력하기(남김, 설정)

    내보내기(묶음, os.path.join(폴더, 결과_파일))
    print("결과 저장: %s (%d개 분류)" % (결과_파일, len(묶음)))


if __name__ == "__main__":
    main()
