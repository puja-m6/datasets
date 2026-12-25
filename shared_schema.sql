-- Prodify shared data layer (SQLite)
-- Roles: DevOps, Scrum Master, CXO, Product Manager, Agile Team
-- dates 'YYYY-MM-DD'; timestamps UTC 'YYYY-MM-DDTHH:MM:SSZ'
-- missing or unparseable = NULL (log in dq_issue), never 0
-- source_ref = sheet row number or JSON path
PRAGMA foreign_keys = ON;  -- set on every connection

-- ===== configuration and lineage =====
CREATE TABLE source_file (file_name TEXT PRIMARY KEY, latest_date TEXT);
CREATE TABLE run_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    as_of_date TEXT NOT NULL,
    cutoff_utc TEXT NOT NULL
);
CREATE TABLE edition (
    edition TEXT PRIMARY KEY CHECK (edition IN ('past','current','next')),
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL CHECK (end_date >= start_date)
);
CREATE TABLE role (role_id TEXT PRIMARY KEY, display_name TEXT NOT NULL, description TEXT);
CREATE TABLE attention_rule (  -- per role, so thresholds are never silently shared
    role_id TEXT NOT NULL REFERENCES role,
    rule_name TEXT NOT NULL CHECK (rule_name IN ('first_review_delay','unmerged_after_creation')),
    threshold_hours REAL NOT NULL,
    PRIMARY KEY (role_id, rule_name)
);
CREATE TABLE dq_issue (
    issue_id INTEGER PRIMARY KEY,
    source_file TEXT NOT NULL REFERENCES source_file,
    source_ref TEXT NOT NULL, field_name TEXT NOT NULL, raw_value TEXT, issue TEXT NOT NULL
);

-- ===== shared dimensions =====
CREATE TABLE team (
    team_id INTEGER PRIMARY KEY,
    project TEXT NOT NULL,
    team_name TEXT NOT NULL,
    organization TEXT,
    UNIQUE (project, team_name)
);
CREATE TABLE sprint (sprint_name TEXT PRIMARY KEY);  -- path prefixes removed

-- Sprint Dates
CREATE TABLE team_sprint (
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (team_id, sprint_name)
);

-- ===== ADO =====

-- Project Data
CREATE TABLE work_item (
    work_item_id INTEGER PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES team,
    current_sprint TEXT REFERENCES sprint,
    issue_type TEXT NOT NULL,
    status TEXT NOT NULL,
    story_points REAL,
    assignee TEXT,
    parent_id INTEGER,
    has_children INTEGER CHECK (has_children IN (0,1)),
    has_acceptance_criteria INTEGER CHECK (has_acceptance_criteria IN (0,1)),
    release_name TEXT,
    milestone TEXT,
    start_date TEXT,
    target_date TEXT,
    completed_date TEXT,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

-- Flow_Prodify_Sprint 22-24
CREATE TABLE work_item_flow (
    work_item_id INTEGER NOT NULL REFERENCES work_item,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    team_id INTEGER NOT NULL REFERENCES team,
    item_type TEXT,
    current_state TEXT,
    new_hrs REAL,
    refined_hrs REAL,
    active_hrs REAL,
    resolved_hrs REAL,
    reopened_hrs REAL,
    testing_hrs REAL,
    closed_hrs REAL,
    total_cycle_hrs REAL,
    state_dates_json TEXT,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (work_item_id, sprint_name)
);

-- Committed_Points
CREATE TABLE sprint_points (
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    committed_points REAL,
    completed_points REAL,
    capacity_points REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (team_id, sprint_name)
);

-- Sprint_Stability
CREATE TABLE sprint_stability (
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    day1_committed_sp REAL,
    abs_delta_sp REAL,
    stability_pct REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (team_id, sprint_name)
);

-- Sprint_Stability_Events
CREATE TABLE scope_change (
    event_id INTEGER PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    event_date TEXT,
    event_type TEXT NOT NULL,
    item_id INTEGER NOT NULL,
    item_type TEXT,
    old_sp REAL,
    new_sp REAL,
    abs_delta_sp REAL,
    change_pct REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

-- Burndown_Data
CREATE TABLE burndown (
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    day TEXT NOT NULL,
    sp_remaining REAL,
    hours_remaining REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (team_id, sprint_name, day)
);

-- Process Adherence
CREATE TABLE process_adherence (
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    parameter TEXT NOT NULL,
    violation_count INTEGER,
    total_applicable INTEGER,
    violation_pct REAL,
    violating_items_json TEXT,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (team_id, sprint_name, parameter)
);

-- Capacity sheets 22-24; no person names
CREATE TABLE capacity (
    capacity_id INTEGER PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES team,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    board_path TEXT,
    activity TEXT,
    capacity_per_day REAL,
    allocation_pct REAL,
    days_off TEXT,
    is_team_days_off INTEGER NOT NULL DEFAULT 0 CHECK (is_team_days_off IN (0,1)),
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

-- Backlog Data: undated snapshot, never a weekly figure
CREATE TABLE backlog_snapshot (
    team_id INTEGER PRIMARY KEY REFERENCES team,
    business_sp REAL,
    technical_sp REAL,
    tech_debt_sp REAL,
    total_sp REAL,
    completed_sp REAL,
    remain_sp REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

-- ===== GitHub =====

CREATE TABLE pull_request (
    repo TEXT NOT NULL,
    pr_number INTEGER NOT NULL,
    team_id INTEGER NOT NULL REFERENCES team,
    state TEXT NOT NULL,
    is_merged INTEGER NOT NULL CHECK (is_merged IN (0,1)),
    created_at TEXT NOT NULL,
    review_requested_at TEXT,
    first_review_at TEXT,
    merged_at TEXT,
    cycle_time_hrs REAL,
    pickup_time_hrs REAL,
    human_pickup_time_hrs REAL,
    total_commits INTEGER,
    rework_commits INTEGER,
    rework_rate REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (repo, pr_number)
);

CREATE TABLE pr_work_item (
    repo TEXT NOT NULL, pr_number INTEGER NOT NULL, work_item_id INTEGER NOT NULL,
    PRIMARY KEY (repo, pr_number, work_item_id),
    FOREIGN KEY (repo, pr_number) REFERENCES pull_request ON DELETE CASCADE
);

-- sprint grain only
CREATE TABLE commit_sprint (
    sprint_name TEXT PRIMARY KEY REFERENCES sprint,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    total_commits INTEGER,
    lines_added INTEGER,
    lines_deleted INTEGER,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

CREATE TABLE commit_sprint_repo (
    sprint_name TEXT NOT NULL REFERENCES commit_sprint,
    org TEXT NOT NULL,
    repo TEXT NOT NULL,
    commits INTEGER,
    additions INTEGER,
    deletions INTEGER,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (sprint_name, org, repo)
);

CREATE TABLE commit_sprint_author (
    sprint_name TEXT NOT NULL REFERENCES commit_sprint,
    author TEXT NOT NULL,
    commits INTEGER,
    additions INTEGER,
    deletions INTEGER,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (sprint_name, author)
);

-- ===== Copilot =====

CREATE TABLE copilot_model_day (
    usage_date TEXT NOT NULL,
    model TEXT NOT NULL,
    sprint_name TEXT NOT NULL REFERENCES sprint,
    code_generations INTEGER,
    interactions INTEGER,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (usage_date, model, sprint_name)
);

-- Tokens_Copilot; lower(trim()) the login when loading
CREATE TABLE copilot_developer_day (
    activity_id INTEGER PRIMARY KEY,
    usage_date TEXT NOT NULL,
    developer TEXT NOT NULL,
    tokens INTEGER,
    interactions INTEGER,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

CREATE TABLE copilot_contribution_sprint (
    sprint_name TEXT PRIMARY KEY REFERENCES sprint,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    lines_added_total INTEGER,
    lines_added_by_copilot INTEGER,
    contribution_pct REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL
);

-- team_label '' = daily total. Combined or unmapped labels keep team_id NULL
CREATE TABLE copilot_cost_day (
    cost_date TEXT NOT NULL,
    team_label TEXT NOT NULL DEFAULT '',
    team_id INTEGER REFERENCES team,
    gross_usd REAL,
    net_usd REAL,
    discount_usd REAL,
    quantity REAL,
    source_file TEXT NOT NULL REFERENCES source_file, source_ref TEXT NOT NULL,
    PRIMARY KEY (cost_date, team_label)
);

-- ===== indexes =====
CREATE INDEX ix_wi_team_completed ON work_item(team_id, completed_date);
CREATE INDEX ix_wi_team_target ON work_item(team_id, target_date);
CREATE INDEX ix_pr_created ON pull_request(created_at);
CREATE INDEX ix_pr_merged ON pull_request(merged_at);
CREATE INDEX ix_scope_date ON scope_change(event_date);

-- ===== shared views =====
CREATE VIEW v_edition_sprint AS      -- an edition can overlap two sprints
SELECT e.edition, s.team_id, s.sprint_name, s.start_date, s.end_date
FROM edition e JOIN team_sprint s
  ON s.start_date <= e.end_date AND s.end_date >= e.start_date;

CREATE VIEW v_work_completed AS
SELECT e.edition, w.team_id, w.issue_type, COUNT(*) AS items,
       SUM(w.story_points) AS story_points, COUNT(w.story_points) AS items_with_sp
FROM edition e CROSS JOIN run_config c JOIN work_item w
  ON w.completed_date BETWEEN e.start_date AND e.end_date AND w.completed_date <= c.as_of_date
GROUP BY e.edition, w.team_id, w.issue_type;

CREATE VIEW v_work_due_next AS       -- only 'Closed' excluded; eligibility unconfirmed
SELECT w.* FROM work_item w JOIN edition e
  ON e.edition = 'next' AND w.target_date BETWEEN e.start_date AND e.end_date
WHERE w.status <> 'Closed';

CREATE VIEW v_work_overdue AS
SELECT w.* FROM work_item w CROSS JOIN run_config c
WHERE w.target_date < c.as_of_date AND w.status <> 'Closed';

CREATE VIEW v_missing_target_date AS
SELECT team_id, issue_type, status, COUNT(*) AS items FROM work_item
WHERE target_date IS NULL GROUP BY team_id, issue_type, status;

CREATE VIEW v_scope_change_weekly AS
SELECT e.edition, s.team_id, s.event_type, COUNT(*) AS events, SUM(s.abs_delta_sp) AS abs_delta_sp
FROM edition e CROSS JOIN run_config c JOIN scope_change s
  ON s.event_date BETWEEN e.start_date AND e.end_date AND s.event_date <= c.as_of_date
GROUP BY e.edition, s.team_id, s.event_type;

CREATE VIEW v_pr_weekly AS
SELECT e.edition, p.team_id,
  SUM(date(p.created_at) BETWEEN e.start_date AND e.end_date) AS prs_created,
  SUM(p.merged_at IS NOT NULL AND p.merged_at <= c.cutoff_utc
      AND date(p.merged_at) BETWEEN e.start_date AND e.end_date) AS prs_merged
FROM edition e CROSS JOIN run_config c JOIN pull_request p ON p.created_at <= c.cutoff_utc
WHERE e.edition <> 'next' GROUP BY e.edition, p.team_id;

CREATE VIEW v_pr_attention AS
SELECT * FROM (
  SELECT r.role_id, r.rule_name, p.repo, p.pr_number, p.team_id,
    (julianday(CASE
        WHEN r.rule_name = 'first_review_delay' AND p.first_review_at <= c.cutoff_utc
          THEN p.first_review_at ELSE c.cutoff_utc END)
     - julianday(CASE r.rule_name WHEN 'first_review_delay'
          THEN p.review_requested_at ELSE p.created_at END)) * 24 AS measured_hours,
    r.threshold_hours, c.cutoff_utc, p.source_file, p.source_ref
  FROM attention_rule r CROSS JOIN run_config c JOIN pull_request p
    ON (r.rule_name = 'first_review_delay' AND p.review_requested_at <= c.cutoff_utc)
    OR (r.rule_name = 'unmerged_after_creation' AND p.created_at <= c.cutoff_utc
        AND (p.merged_at IS NULL OR p.merged_at > c.cutoff_utc))
) WHERE (rule_name = 'first_review_delay' AND measured_hours > threshold_hours)
     OR (rule_name = 'unmerged_after_creation' AND measured_hours >= threshold_hours);

CREATE VIEW v_pr_carry_over AS
SELECT p.repo, p.pr_number, p.team_id,
  CASE WHEN lower(p.state) = 'open' THEN 'confirmed_open' ELSE 'status_ambiguous' END AS carry_status,
  p.source_file, p.source_ref
FROM pull_request p CROSS JOIN run_config c
WHERE p.created_at <= c.cutoff_utc AND (p.merged_at IS NULL OR p.merged_at > c.cutoff_utc);

CREATE VIEW v_copilot_usage_weekly AS  -- no row = no data
SELECT e.edition, u.model, SUM(u.code_generations) AS code_generations,
       SUM(u.interactions) AS interactions, MAX(u.usage_date) AS data_through
FROM edition e CROSS JOIN run_config c JOIN copilot_model_day u
  ON u.usage_date BETWEEN e.start_date AND e.end_date AND u.usage_date <= c.as_of_date
GROUP BY e.edition, u.model;

CREATE VIEW v_copilot_active_developers AS
SELECT e.edition, COUNT(DISTINCT d.developer) AS active_developers, MAX(d.usage_date) AS data_through
FROM edition e CROSS JOIN run_config c JOIN copilot_developer_day d
  ON d.usage_date BETWEEN e.start_date AND e.end_date AND d.usage_date <= c.as_of_date
WHERE d.interactions > 0 OR d.tokens > 0
GROUP BY e.edition;

CREATE VIEW v_copilot_cost_weekly AS
SELECT e.edition, k.team_label, SUM(k.gross_usd) AS gross_usd, SUM(k.net_usd) AS net_usd,
       SUM(k.discount_usd) AS discount_usd, SUM(k.quantity) AS quantity,
       MAX(k.cost_date) AS data_through
FROM edition e CROSS JOIN run_config c JOIN copilot_cost_day k
  ON k.cost_date BETWEEN e.start_date AND e.end_date AND k.cost_date <= c.as_of_date
GROUP BY e.edition, k.team_label;

-- ===== seed values from devops_config.json =====
INSERT INTO run_config VALUES (1, '2026-12-23', '2026-12-23T23:59:59Z');
INSERT INTO edition VALUES ('past','2026-12-14','2026-12-20'),
  ('current','2026-12-21','2026-12-27'), ('next','2026-12-28','2027-01-03');
-- PR rules are seeded for DevOps only; add rows to apply them to other roles.
-- Load the other roles from Role_Definitions with INSERT OR IGNORE.
INSERT INTO role (role_id, display_name) VALUES ('DEVOPS', 'DevOps');
INSERT INTO attention_rule VALUES ('DEVOPS','first_review_delay',24),
  ('DEVOPS','unmerged_after_creation',72);
