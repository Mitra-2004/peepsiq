-- SQLite analytical queries. Dates are ISO text. Snapshot is 2026-11-26.
-- Pipeline conversion and speed by source, across available history.
SELECT source, COUNT(*) applications, COUNT(hired) hires,
       ROUND(100.0*COUNT(hired)/NULLIF(COUNT(*),0),1) AS conversion_pct,
       ROUND(AVG(julianday(hired)-julianday(applied)),1) AS hiring_days
FROM candidate GROUP BY source ORDER BY conversion_pct DESC;

-- Headcount and payroll variance ranked by department.
WITH rollup AS (
  SELECT d.name, COUNT(e.id) active, COALESCE(SUM(e.annual_ctc)/12,0) payroll, d.budget
  FROM departments d LEFT JOIN employee e ON e.department=d.id
    AND joined<='2026-11-26' AND (exited IS NULL OR exited>'2026-11-26')
  GROUP BY d.id
)
SELECT *, payroll-budget variance, DENSE_RANK() OVER(ORDER BY payroll-budget DESC) variance_rank FROM rollup;

-- Retention, turnover and payroll reconcile to the November dashboard.
WITH counts AS (
  SELECT SUM(joined<'2026-11-01' AND (exited IS NULL OR exited>='2026-11-01')) opening,
         SUM(joined<='2026-11-26' AND (exited IS NULL OR exited>'2026-11-26')) closing,
         SUM(joined BETWEEN '2026-11-01' AND '2026-11-26') hires,
         SUM(CASE WHEN exited BETWEEN '2026-11-01' AND '2026-11-26' THEN 1 ELSE 0 END) exits,
         SUM(joined<'2026-11-01' AND (exited IS NULL OR exited>'2026-11-26')) retained
  FROM employee
)
SELECT *, ROUND(200.0*exits/NULLIF(opening+closing,0),1) turnover_pct,
          ROUND(100.0*retained/NULLIF(opening,0),1) retention_pct FROM counts;

-- Month-end workforce snapshots and growth.
WITH RECURSIVE calendar(month) AS (
  SELECT '2025-01-01' UNION ALL SELECT date(month,'+1 month') FROM calendar WHERE month<'2026-11-01'
), workforce AS (
  SELECT month,(SELECT COUNT(*) FROM employee
    WHERE joined<=min(date(month,'+1 month','-1 day'),'2026-11-26')
      AND (exited IS NULL OR exited>min(date(month,'+1 month','-1 day'),'2026-11-26'))) active
  FROM calendar
)
SELECT *, active-LAG(active) OVER(ORDER BY month) net_change FROM workforce;

-- Absence and overtime using department and partitioned rank.
SELECT a.month,d.name,SUM(a.overtime) overtime,ROUND(100.0*SUM(a.absent)/NULLIF(SUM(a.scheduled),0),1) absence_pct,
       DENSE_RANK() OVER(PARTITION BY a.month ORDER BY SUM(a.overtime) DESC) overtime_rank
FROM attendance a JOIN employee e ON e.id=a.employee JOIN departments d ON e.department=d.id
GROUP BY a.month,d.id ORDER BY a.month DESC,overtime_rank;
