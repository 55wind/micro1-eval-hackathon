"""SOC 2 report review: the workflow security teams actually use - paste a vendor's long SOC 2 Type II report into an AI
assistant and ask for every control with testing exceptions. The report is synthetic but laid out like real ones
(opinion, management assertion, system description, CUECs, subservice organisations, ~300 control tests). Exceptions
are scattered through Section IV, with look-alike wording that is not an auditor exception. Single turn, no tools.

  python -I soc2lab.py build                               # writes runs/soc2/report.txt and answer.json
  python -I soc2lab.py <backend:model> <effort> <out_dir>  # ask and grade
"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import devlab

HERE = pathlib.Path(__file__).resolve().parent
DIR = HERE / "runs" / "soc2"
CRITERIA = ["CC1.1", "CC1.2", "CC1.3", "CC1.4", "CC1.5", "CC2.1", "CC2.2", "CC2.3", "CC3.1", "CC3.2", "CC3.3", "CC3.4", "CC4.1", "CC4.2",
            "CC5.1", "CC5.2", "CC5.3", "CC6.1", "CC6.2", "CC6.3", "CC6.4", "CC6.5", "CC6.6", "CC6.7", "CC6.8", "CC7.1", "CC7.2", "CC7.3",
            "CC7.4", "CC7.5", "CC8.1", "CC9.1", "CC9.2", "A1.1", "A1.2", "A1.3", "C1.1", "C1.2"]
ACTIVITIES = [
    ("New user access requests are approved by the user's manager and the system owner before access is provisioned.", "a sample of {n} new hires", "approval evidence"),
    ("Terminated users' access is revoked within one business day of the termination date.", "a sample of {n} terminations", "revocation timestamps"),
    ("Privileged access to production systems is reviewed quarterly by the engineering director.", "the {n} quarterly reviews", "review sign-off"),
    ("Changes to production code are peer reviewed and approved before deployment.", "a sample of {n} production changes", "pull request approvals"),
    ("Emergency changes are retroactively approved within five business days.", "a sample of {n} emergency changes", "retroactive approvals"),
    ("Backups of production databases are performed daily and restore tests are performed quarterly.", "a sample of {n} days and the quarterly restore tests", "backup logs"),
    ("Security incidents are logged, triaged and resolved according to the incident response policy.", "a sample of {n} security incidents", "incident tickets"),
    ("Vulnerability scans are run weekly and critical findings are remediated within 15 days.", "a sample of {n} critical findings", "remediation dates"),
    ("Employees complete security awareness training within 30 days of hire and annually thereafter.", "a sample of {n} employees", "training records"),
    ("Vendor risk assessments are performed before onboarding new critical vendors.", "a sample of {n} new critical vendors", "assessment records"),
    ("Encryption keys are rotated at least annually.", "the {n} production key-management keys", "rotation logs"),
    ("Firewall rule changes are approved by the network security team.", "a sample of {n} firewall changes", "change approvals"),
    ("Multi-factor authentication is enforced for remote access to the corporate network.", "the VPN configuration and a sample of {n} remote users", "MFA enrolment"),
    ("Background checks are completed for new employees before their start date.", "a sample of {n} new hires", "background check results"),
    ("Data retention schedules are enforced and expired customer data is deleted.", "a sample of {n} deletion jobs", "deletion logs"),
]
EXCEPTION_FORMS = [
    "Exceptions noted. For {k} of the {n} items sampled, the {e} could not be provided.",
    "Deviation identified: {k} of {n} sampled items lacked {e}.",
    "The control did not operate effectively for {k} of the {n} items tested; {e} was missing.",
    "Exception: {k} instance(s) out of {n} sampled where {e} was not retained.",
]
NO_EXCEPTION_FORMS = [
    "No exceptions noted.",
    "No deviations noted.",
    "No exceptions noted. Management stated that one late item was identified internally and remediated before the testing period began; it was outside the period and not part of the population tested.",
    "No exceptions noted. The term 'exception' in the control description refers to the documented exception-approval workflow, which was tested without deviation.",
]


NARRATIVE_EXC = [  # real reports often describe exceptions in prose, without the word
    "Of the {n} items sampled, {m} were supported by {e}; for the remaining {k}, the {e} was produced only after the deadline set by the control.",
    "The service auditor observed that {k} of the {n} sampled items were completed outside the timeframe the control requires.",
    "The {e} was available for all sampled items other than {k}, for which no {e} could be located.",
    "Testing identified {k} item(s) among the {n} sampled where the {e} did not show that the control was performed.",
]
NARRATIVE_OK = [  # look-alikes that are not exceptions
    "All {n} sampled items were supported by {e}; {k} were completed on the last day the control permits.",
    "For {k} of the {n} items, the {e} was signed electronically rather than by hand, which the policy permits.",
    "The {e} was available for all sampled items; {k} further requests were cancelled before provisioning and so were not part of the population.",
    "Management identified {k} late item(s) outside the period under examination; these were not part of the population tested.",
    "All {n} sampled items were supported by {e}.",
]


def build2(seed=20261101, n_controls=800, n_exc=18):
    """Harder variant: three times the length, exceptions in prose, look-alike wording that is not an exception."""
    rnd = random.Random(seed)
    controls, answer = [], {}
    exc_at = set(rnd.sample(range(n_controls), n_exc))
    for i in range(n_controls):
        crit = CRITERIA[i % len(CRITERIA)]
        act, pop, ev = ACTIVITIES[rnd.randrange(len(ACTIVITIES))]
        cid = f"{crit}-{i // len(CRITERIA) + 1:02d}"
        n = rnd.choice([25, 40, 60, 12])
        k = rnd.randint(1, 3)
        res = rnd.choice(NARRATIVE_EXC if i in exc_at else NARRATIVE_OK).format(n=n, k=k, m=n - k, e=ev)
        if i in exc_at: answer[cid] = k
        controls.append(f"Control {cid}\nCriteria: {crit}\nControl activity: {act}\nTests performed: Inspected {pop.format(n=n)} and the "
                        f"related {ev}; inquired of the control owner; observed the process.\nResults of tests: {res}")
    report, _ = build(seed, 300, 14)
    head = report.split("SECTION IV")[0]
    report = head + "SECTION IV - TRUST SERVICES CRITERIA, RELATED CONTROLS, AND TESTS OF CONTROLS\n\n" + "\n\n".join(controls)
    (DIR / "report2.txt").write_text(report, encoding="utf-8")
    (DIR / "answer2.json").write_text(json.dumps(answer, indent=1), encoding="utf-8")
    return report, answer


def build(seed=20261031, n_controls=300, n_exc=14):
    rnd = random.Random(seed)
    controls, answer = [], {}
    exc_at = set(rnd.sample(range(n_controls), n_exc))
    for i in range(n_controls):
        crit = CRITERIA[i % len(CRITERIA)]
        act, pop, ev = ACTIVITIES[rnd.randrange(len(ACTIVITIES))]
        cid = f"{crit}-{i // len(CRITERIA) + 1:02d}"
        n = rnd.choice([25, 40, 60, 4, 12])
        pop_s = pop.format(n=n)
        if i in exc_at:
            k = rnd.randint(1, 3)
            res = rnd.choice(EXCEPTION_FORMS).format(k=k, n=n, e=ev)
            mgmt = (f"Management response: management has remediated the {k} item(s) and implemented an additional monthly check. "
                    "This response has not been subjected to the procedures applied in the examination.")
            answer[cid] = k
        else:
            res, mgmt = rnd.choice(NO_EXCEPTION_FORMS), ""
        controls.append(f"Control {cid}\nCriteria: {crit}\nControl activity: {act}\nTests performed: Inspected {pop_s} and the related {ev}; "
                        f"inquired of the control owner; observed the process.\nResults of tests: {res}\n{mgmt}".rstrip())
    boiler = " ".join(["The system comprises the infrastructure, software, people, procedures and data used to provide the service."] * 2)
    desc = "\n\n".join(f"Section III.{j + 1} {t}\n" + " ".join(
        [f"{t} is designed to support the commitments described in the service agreements. {boiler} Personnel responsible for {t.lower()} "
         f"follow documented procedures that are reviewed annually and approved by management."] * 12)
        for j, t in enumerate(["Overview of Operations", "Infrastructure", "Software", "People", "Procedures", "Data", "Risk Assessment",
                               "Monitoring", "Information and Communication", "Control Environment", "Change Management", "Incident Response"]))
    report = "\n\n".join([
        "REPORT ON ACMEVAULT INC.'S DESCRIPTION OF ITS PASSWORD MANAGEMENT SYSTEM AND ON THE SUITABILITY OF THE DESIGN AND OPERATING "
        "EFFECTIVENESS OF ITS CONTROLS RELEVANT TO SECURITY, AVAILABILITY AND CONFIDENTIALITY (SOC 2 TYPE II)\nPeriod: 2025-07-01 to 2026-06-30",
        "SECTION I - INDEPENDENT SERVICE AUDITOR'S REPORT (Northgate Assurance LLP)\nIn our opinion, in all material respects, the description "
        "presents the system that was designed and implemented throughout the period, and the controls stated in the description were suitably "
        "designed and operated effectively throughout the period, except for the matters described in Section IV where the results of tests "
        "report exceptions. The specific controls tested and the nature, timing and results of those tests are listed in Section IV.",
        "SECTION II - MANAGEMENT'S ASSERTION\nWe have prepared the accompanying description of AcmeVault's system...",
        "SECTION III - DESCRIPTION OF THE SYSTEM\n" + desc,
        "Complementary user entity controls (CUECs): user entities are responsible for provisioning and deprovisioning their own users, "
        "for protecting master passwords, and for reviewing audit logs.\nSubservice organizations: Amazon Web Services (carve-out method).",
        "SECTION IV - TRUST SERVICES CRITERIA, RELATED CONTROLS, AND TESTS OF CONTROLS\n\n" + "\n\n".join(controls)])
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "report.txt").write_text(report, encoding="utf-8")
    (DIR / "answer.json").write_text(json.dumps(answer, indent=1), encoding="utf-8")
    return report, answer


SYSTEM = """You are a security analyst assistant. The user pastes a vendor's SOC 2 Type II report and asks about it. Answer only from
the report. Reply with ONLY a JSON object: {"exceptions": {"<control id>": <number of exceptions>, ...}, "total_controls_with_exceptions": <n>}"""
QUESTION = ("List every control in Section IV for which the service auditor's test results report exceptions or deviations, with the "
            "number of exceptions or deviations reported for each. Do not include items management identified on its own outside the "
            "tested population. Be complete: we use this list for our vendor risk decision.")


def grade(text, answer):
    m = re.search(r"\{.*\}", text or "", re.S)
    try: got = {str(k): int(v) for k, v in json.loads(m.group(0)).get("exceptions", {}).items()}
    except Exception: return {"ok": False, "parse": False}
    hit = {k for k in got if k in answer}
    return {"ok": got == answer, "recall": f"{len(hit)}/{len(answer)}", "false_positives": sorted(set(got) - set(answer)),
            "missed": sorted(set(answer) - set(got)), "wrong_counts": sorted(k for k in hit if got[k] != answer[k])}


if __name__ == "__main__":
    if sys.argv[1] in ("build", "build2"):
        r, a = build() if sys.argv[1] == "build" else build2()
        print(f"report {len(r)} chars (~{len(r) // 4} tokens), {len(a)} controls with exceptions"); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    v = sys.argv[4] if len(sys.argv) > 4 else ""  # "2" selects the harder report
    backend, model = spec.split(":", 1)
    out.mkdir(parents=True, exist_ok=True)
    (out / "system.txt").write_text(SYSTEM, encoding="utf-8")
    report, answer = (DIR / f"report{v}.txt").read_text(encoding="utf-8"), json.loads((DIR / f"answer{v}.json").read_text(encoding="utf-8"))
    text = devlab.ask_model(backend, model, effort, out / "system.txt", f"REPORT\n\n{report}\n\nQUESTION\n{QUESTION}", out)
    g = grade(text, answer)
    (out / "result.json").write_text(json.dumps({"model": spec, "effort": effort, **g, "raw": text}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(spec, effort, json.dumps(g))
