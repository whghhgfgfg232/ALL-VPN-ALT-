#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тесты архива (country_history, removed_servers, removal_log, all_vpn_archive).

Запуск из корня репозитория:  python3 -m unittest tools/test_archive.py
Данные синтетические и существуют только во временном каталоге; в репозиторий они не пишутся.
Используются настоящие функции update_sub.py: collect_nodes, select_text_nodes,
build_text_response и run_archive.
"""
import json
import os
import random
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
import update_sub as U  # noqa: E402


def mk_key(i):
    return ("vless://11111111-2222-3333-4444-%012d@10.%d.%d.%d:443?security=none&type=tcp"
            % (i, (i // 65536) % 256, (i // 256) % 256, i % 256 or 1))


def mk_node(i, cc="DE", src="S1", wl=False, pad=0):
    key = mk_key(i)
    name = "srv%d%s" % (i, "x" * pad)
    return {
        "key": key, "name": name, "host": U.host_of(key),
        "groups": {"hiddifycode"}, "sources": {src}, "whitelist": wl,
        "cc": cc, "warp": False, "real": U.flag_of(cc), "declared": None,
        "author": "Тест", "display": U.build_display("Тест", U.flag_of(cc), None, name), "xray": None,
    }


def mk_result(src, keys_names, status="200", sid=None):
    uris = ["%s#%s" % (k, n) for k, n in keys_names]
    return {"source": {"id": src, "author": "Тест", "group": "g", "isWhitelist": False},
            "status": status, "error": "" if status == "200" else "HTTP %s" % status,
            "host": "test", "chars": 0, "format": "URI", "uris": uris, "added": 0, "bytes": 0}


def geo_line():
    return "IPv4: 0 | тест"


class Harness:
    """Повторяет последовательность main() для одного запуска на заданных данных."""

    def __init__(self, root):
        self.root = root
        self.prev_text = None
        self.k = 0

    def run(self, nodes, results, seed, hours=None):
        self.k += 1
        now = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
        from datetime import timedelta
        now = now + timedelta(hours=self.k if hours is None else hours)
        random.seed(seed)
        selected, _, _, _ = U.select_text_nodes(nodes, results, geo_line())
        text = U.build_text_response(selected, results, geo_line())
        info = U.run_archive(self.root, now, self.prev_text, nodes, selected, results,
                             geo_line(), len(text.encode("utf-8")))
        with open(os.path.join(self.root, "sub.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        self.prev_text = text
        return info, text

    def load(self, name):
        with open(os.path.join(self.root, name), encoding="utf-8") as f:
            return json.load(f)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="arch_test_")
        self.h = Harness(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def results_for(self, nodes, src="S1", status="200"):
        return [mk_result(src, [(n["key"], n["name"]) for n in nodes], status=status)]

    # 1. Появление, исчезновение и возвращение страны
    def test_country_appear_disappear_return(self):
        de = [mk_node(i, "DE") for i in range(3)]
        self.h.run(de, self.results_for(de), seed=1)
        nl = [mk_node(100 + i, "NL") for i in range(2)]
        both = de + nl
        self.h.run(both, self.results_for(both), seed=1)
        c = self.h.load("country_history.json")["countries"]
        self.assertIn("NL", c)
        self.assertEqual(c["NL"]["status"], "active")
        self.assertEqual([e["type"] for e in c["NL"]["events"]], ["appeared"])

        self.h.run(de, self.results_for(de), seed=1)
        c = self.h.load("country_history.json")["countries"]
        self.assertEqual(c["NL"]["status"], "removed")
        self.assertEqual(c["NL"]["records_now"], 0)
        self.assertEqual(c["NL"]["snapshots"][-1]["records"], 0)

        self.h.run(both, self.results_for(both), seed=1)
        c = self.h.load("country_history.json")["countries"]
        self.assertEqual(c["NL"]["status"], "active")
        self.assertEqual(c["NL"]["returns"], 1)
        self.assertEqual([e["type"] for e in c["NL"]["events"]], ["appeared", "disappeared", "returned"])
        self.assertEqual(c["NL"]["first_seen"], "2026-12-28T12:00:00Z")
        self.assertEqual(c["DE"]["runs_present"], 4)

    # 2. Дубликаты: одна запись в нескольких источниках не даёт двух записей
    def test_duplicates_collapse(self):
        a = mk_node(1, "DE")
        results = [mk_result("S1", [(a["key"], "a")]), mk_result("S2", [(a["key"], "a2"), (a["key"], "a3")])]
        nodes = U.collect_nodes(results)
        self.assertEqual(len(nodes), 1)
        self.h.run(nodes, results, seed=1)
        log = self.h.load("removal_log.json")["runs"][-1]
        self.assertEqual(log["collapsed_duplicates_or_invalid"], 2)
        self.assertEqual(log["nodes_before"], 1)
        removed = self.h.load("removed_servers.json")
        self.assertEqual(removed["events_total"], 0)

    # 3. Очистка при превышении 4 МБ: причина запуска size_limit, записи random_cleanup
    def test_size_limit_cleanup_random_reason(self):
        big = [mk_node(i, "DE" if i % 3 else "NL", pad=1000) for i in range(4500)]
        results = self.results_for(big)
        self.h.run(big, results, seed=1)
        self.h.run(big, results, seed=2)  # другой случайный отбор -> часть записей уходит
        log = self.h.load("removal_log.json")["runs"]
        last = log[-1]
        self.assertGreater(last["size_before_bytes"], U.CLIENT_LIMIT_BYTES)
        self.assertTrue(last["limit_4mb_exceeded"])
        self.assertEqual(last["cause"], "size_limit")
        self.assertLess(last["size_after_bytes"], U.TEXT_BUDGET_BYTES + 1)
        self.assertEqual(last["nodes_before"], 4500)
        self.assertEqual(last["cleanup_removed"], 4500 - last["nodes_after"])
        self.assertGreater(last["subscription_removed"], 0)
        self.assertGreater(last["by_reason"]["random_cleanup"], 0)
        removed = self.h.load("removed_servers.json")
        self.assertEqual(removed["events_total"], last["subscription_removed"])
        self.assertTrue(all(r["reason"] == "random_cleanup" for r in removed["records"]))
        self.assertEqual(removed["reason_totals"]["random_cleanup"], removed["events_total"])

    # 4. Источник перестал публиковать запись -> source_removed; источник недоступен -> unknown
    def test_source_removed_vs_unknown(self):
        a = [mk_node(i, "DE", src="S1") for i in range(3)]
        b = [mk_node(10 + i, "FR", src="S2") for i in range(2)]
        self.h.run(a + b, [mk_result("S1", [(n["key"], n["name"]) for n in a]),
                           mk_result("S2", [(n["key"], n["name"]) for n in b])], seed=1)
        # S1 отвечает, но без записи a[0]; S2 не отвечает -> записи b не должны считаться удалёнными по решению источника
        res = [mk_result("S1", [(n["key"], n["name"]) for n in a[1:]]),
               mk_result("S2", [], status="timeout")]
        self.h.run(a[1:], res, seed=1)
        recs = {r["host"]: r for r in self.h.load("removed_servers.json")["records"]}
        gone = U.host_of(a[0]["key"])
        self.assertEqual(recs[gone]["reason"], "source_removed")
        self.assertEqual(recs[gone]["country"], "DE")
        for n in b:
            self.assertEqual(recs[U.host_of(n["key"])]["reason"], "unknown")
            self.assertEqual(recs[U.host_of(n["key"])]["country"], "FR")

    # 5. Без географических данных: страна Unknown
    def test_missing_geo_is_unknown(self):
        nodes = [mk_node(i, None) for i in range(2)]
        for n in nodes:
            n["cc"] = None
            n["real"] = None
            n["display"] = U.build_display("Тест", None, None, n["name"])
        self.h.run(nodes, self.results_for(nodes), seed=1)
        c = self.h.load("country_history.json")["countries"]
        self.assertEqual(list(c.keys()), ["Unknown"])
        self.assertEqual(c["Unknown"]["records_now"], 2)

    # 6. Повторный запуск с теми же данными и тем же отбором: новых событий нет
    def test_rerun_no_duplicate_events(self):
        nodes = [mk_node(i, "DE" if i % 2 else "NL", pad=800) for i in range(4000)]
        results = self.results_for(nodes)
        self.h.run(nodes, results, seed=7)
        self.h.run(nodes, results, seed=8)
        before = self.h.load("removed_servers.json")
        self.h.run(nodes, results, seed=8)
        after = self.h.load("removed_servers.json")
        self.assertEqual(before["events_total"], after["events_total"])
        self.assertEqual(len(before["records"]), len(after["records"]))
        self.assertEqual(
            [(r["id"], r["removed_at"]) for r in before["records"]],
            [(r["id"], r["removed_at"]) for r in after["records"]])

    # 6б. Повторная запись с той же отметкой времени не дублирует страны и журнал
    def test_same_timestamp_is_idempotent(self):
        nodes = [mk_node(i, "DE") for i in range(3)]
        results = self.results_for(nodes)
        now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        text = U.build_text_response(nodes, results, geo_line())
        for _ in range(2):
            U.run_archive(self.tmp, now, None, nodes, nodes, results, geo_line(), len(text.encode()))
        self.assertEqual(len(self.h.load("removal_log.json")["runs"]), 1)
        self.assertEqual(len(self.h.load("country_history.json")["countries"]["DE"]["snapshots"]), 1)

    # 7. Единый архив: версия, дата, все разделы; без секретов (UUID и ключей)
    def test_bundle_format_and_no_secrets(self):
        nodes = [mk_node(i, "DE", pad=900) for i in range(4000)]
        results = self.results_for(nodes)
        self.h.run(nodes, results, seed=1)
        self.h.run(nodes, results, seed=2)
        bundle = self.h.load("all_vpn_archive.json")
        for key in ["format", "format_version", "created_utc", "summary", "country_history",
                    "removed_servers", "removal_log"]:
            self.assertIn(key, bundle)
        self.assertEqual(bundle["format_version"], U.ARCHIVE_VERSION)
        raw = json.dumps(bundle)
        self.assertNotIn("11111111-2222-3333-4444", raw)  # UUID не попадает в архив
        self.assertNotIn("security=none", raw)
        for r in bundle["removed_servers"]["records"]:
            self.assertEqual(len(r["id"]), 16)  # отпечаток, а не ключ

    # 8. Файлы записаны атомарно: нет .tmp, JSON читается
    def test_atomic_no_tmp_left(self):
        nodes = [mk_node(i, "DE") for i in range(3)]
        self.h.run(nodes, self.results_for(nodes), seed=1)
        leftovers = [f for f in os.listdir(self.tmp) if f.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    # 9. Первый запуск без предыдущей подписки: никаких удалений
    def test_first_run_no_removals(self):
        nodes = [mk_node(i, "DE") for i in range(3)]
        info, _ = self.h.run(nodes, self.results_for(nodes), seed=1)
        self.assertEqual(info["removed_now"], 0)

    # 10. Ошибка архива не должна ломать основной результат: функция исключений не глотает,
    # изоляция делается в main(); проверяем, что parse_sub_text устойчив к мусору
    def test_parse_sub_text_tolerates_garbage(self):
        text = "# comment\n\nnot a uri\nvless://\n" + U.build_text_response(
            [mk_node(1, "DE")], self.results_for([mk_node(1, "DE")]), geo_line())
        members = U.parse_sub_text(text)
        self.assertEqual(len(members), 1)
        only = next(iter(members.values()))
        self.assertEqual(only["country"], "DE")
        self.assertEqual(only["protocol"], "VLESS")

    # 11. Отпечаток vmess не зависит от имени
    def test_vmess_fingerprint_ignores_name(self):
        import base64
        j1 = {"add": "10.0.0.1", "port": "443", "id": "11111111-2222-3333-4444-000000000001", "ps": "A"}
        j2 = dict(j1, ps="B")
        k1 = "vmess://" + base64.b64encode(json.dumps(j1).encode()).decode()
        k2 = "vmess://" + base64.b64encode(json.dumps(j2).encode()).decode()
        self.assertEqual(U.node_fingerprint(k1), U.node_fingerprint(k2))

    # 12. Нет ни одного ответа источников (например, нет сети): архив не меняется
    def test_offline_run_is_skipped(self):
        nodes = [mk_node(i, "DE") for i in range(3)]
        self.h.run(nodes, self.results_for(nodes), seed=1)
        def snap():
            out = {}
            for f in ["removed_servers.json", "country_history.json", "removal_log.json"]:
                with open(os.path.join(self.tmp, f), encoding="utf-8") as fh:
                    out[f] = fh.read()
            return out
        before = snap()
        offline = [mk_result("S1", [], status="timeout")]
        info, _ = self.h.run([], offline, seed=1)
        self.assertTrue(info["skipped"])
        self.assertEqual(before, snap())

    # 12б. Сбой (пустой sub.txt) между двумя успешными запусками не стирает историю
    def test_outage_does_not_erase_state(self):
        a = [mk_node(i, "DE") for i in range(3)]
        self.h.run(a, self.results_for(a), seed=1)
        # Имитируем сбой, после которого sub.txt перезаписан пустым (как делает сборщик без источников)
        with open(os.path.join(self.tmp, "sub.txt"), "w", encoding="utf-8") as f:
            f.write("#profile-title: пусто\n")
        self.h.prev_text = "#profile-title: пусто\n"
        b = [mk_node(i, "DE") for i in range(3, 6)]  # новые записи, старые исчезли из источника
        res = [mk_result("S1", [(n["key"], n["name"]) for n in b])]
        info, _ = self.h.run(b, res, seed=1)
        recs = self.h.load("removed_servers.json")["records"]
        self.assertEqual(sum(1 for r in recs if r["reason"] == "source_removed"), 3)

    # 13. Реальный файл подписки из репозитория разбирается без ошибок
    def test_real_sub_txt_parses(self):
        path = os.path.join(ROOT, "sub.txt")
        if not os.path.exists(path):
            self.skipTest("sub.txt отсутствует")
        with open(path, encoding="utf-8") as f:
            members = U.parse_sub_text(f.read())
        self.assertGreater(len(members), 1000)
        self.assertTrue(all(len(k) == 16 for k in members))


if __name__ == "__main__":
    unittest.main()
