-- 구별 병의원·응급실 운영·종합병원 수 + 응급실을 운영하는 종합병원 이름(병원 하나당 한 줄)
-- 실행: uv run python -m hc.sql sql/day11_emer_hosp.sql
-- DUTYDIVNAM = '종합병원' 이 종합병원, DUTYERYN = '1' 이 응급실 운영(2 = 미운영)
-- 여러 날짜 폴더를 받아 두면 같은 병원이 중복되므로 HPID(병원 ID)로 한 번씩만 센다
WITH h AS (
  SELECT DISTINCT ON (HPID) *, split_part(DUTYADDR, ' ', 2) AS 구
  FROM (SELECT unnest(TbHospitalInfo.row, recursive := true)
        FROM read_json_auto('data/raw/seoul/TbHospitalInfo/*/page_*.json'))
),
gu AS (                                    -- day11_hosp.sql 과 같은 구별 집계
  SELECT 구,
         count(*)                                        AS 병의원,
         count(*) FILTER (WHERE DUTYERYN = '1')          AS 응급실운영,
         count(*) FILTER (WHERE DUTYDIVNAM = '종합병원') AS 종합병원
  FROM h
  GROUP BY 구
)
SELECT gu.구, gu.병의원, gu.응급실운영, gu.종합병원, h.DUTYNAME AS 병원명
FROM gu
JOIN h ON h.구 = gu.구
WHERE h.DUTYDIVNAM = '종합병원' AND h.DUTYERYN = '1'
ORDER BY gu.응급실운영 DESC, gu.구, 병원명;
