"""Keyword sets shared by s05/s10."""
import re

PERIOP = re.compile(r"an(a)?esthe|analges|sedat|nerve block|\bblock\b|postoperative|post-operative|post operative|perioperative|"
                    r"peri-operative|intraoperative|intra-operative|emergence|ponv|shivering|intubation|extubation|laryngoscop|"
                    r"surgery|surgical|ectomy|otomy|plasty|arthroscop|colonoscop|endoscop|bronchoscop|cesarean|caesarean|"
                    r"c-section|labou?r pain|epidural|spinal|cardiopulmonary bypass|craniotomy|tonsillectomy|catheteri[sz]ation|"
                    r"procedur|delirium after|after surgery|before surgery|premedication|neuromuscular", re.I)
ANES = {"lidocaine", "bupivacaine", "ropivacaine", "levobupivacaine", "mepivacaine", "chloroprocaine", "prilocaine",
        "articaine", "tetracaine", "propofol", "ketamine", "esketamine", "dexmedetomidine", "midazolam", "remimazolam",
        "fentanyl", "sufentanil", "remifentanil", "alfentanil", "morphine", "hydromorphone", "oxycodone", "tramadol",
        "nalbuphine", "butorphanol", "methadone", "sevoflurane", "desflurane", "isoflurane", "nitrous oxide", "xenon",
        "etomidate", "thiopental", "magnesium sulfate", "ketorolac", "acetaminophen", "paracetamol", "ibuprofen",
        "parecoxib", "celecoxib", "diclofenac", "gabapentin", "pregabalin", "neostigmine", "sugammadex", "rocuronium",
        "cisatracurium", "succinylcholine", "atropine", "glycopyrronium", "ondansetron", "granisetron", "palonosetron",
        "droperidol", "haloperidol", "dexamethasone", "clonidine", "esmolol", "nicardipine", "tranexamic acid",
        "ephedrine", "phenylephrine", "norepinephrine", "oxytocin", "carbetocin", "metoclopramide", "aprepitant",
        "remimazolam besylate", "lornoxicam", "flurbiprofen", "nefopam", "hyoscine butylbromide", "scopolamine",
        "diazepam", "lorazepam", "melatonin", "pethidine", "meperidine", "buprenorphine", "naloxone", "esmolol",
        "labetalol", "methylene blue", "sodium chloride", "glucose", "oxygen", "methocarbamol", "duloxetine"}
GVHD = re.compile(r"gvhd|graft[- ]versus[- ]host|graft vs\.? host", re.I)
CMP = {"ACTIVE_COMPARATOR", "PLACEBO_COMPARATOR", "SHAM_COMPARATOR", "NO_INTERVENTION"}

