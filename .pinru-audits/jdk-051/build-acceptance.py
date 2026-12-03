#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).parent
HASH_P = "fe011a4f0cb993c21a4c0a6e98c1eec0d14be160d2d19359f6e0302648bf095f"
HASH_T = "687411e5b7e08e4ffbee5b0e68520d69ea69afc02c0d2c1e90e766006d3fbd01"


def task(tid, goal, cat, quote, attempt, observed, expected, feats, hards, decision, sources, changes, minimality, acc):
    return {
        "id": tid,
        "difficulty": "困难",
        "goal": goal,
        "categoryEvidence": cat,
        "baselineGap": {
            "quote": quote,
            "attempt": attempt,
            "observed": observed,
            "expected": expected,
            "log": "logs/baseline-gap.log",
        },
        "features": [{"kind": k, "quote": q, "reason": r} for k, q, r in feats],
        "hardConstraints": [{"quote": q, "reasoning": r, "failureCase": f} for q, r, f in hards],
        "designDecision": decision,
        "sourceEvidence": [{"path": p, "quote": q} for p, q in sources],
        "changes": [{"path": p, "action": a, "reason": r} for p, a, r in changes],
        "p6Workload": {
            "status": "estimated",
            "necessaryWork": decision["remainingDecision"] + " 另需接入地图、潮汐、档案与对照实例。",
            "efficientPathAnalysis": "允许批量读五个模块入口与文档类型、合并编辑求解器与界面、一次跑类型检查和浏览器对照；即便如此仍要建立本构模型、对照场景和跨模块验收，不能从五文件下界推出调用数。",
            "estimate": None,
            "runs": [],
        },
        "minimality": minimality,
        "acceptance": acc,
        "review": {
            "difficultyGates": {"H1": True, "H2": True, "H3": True},
            "p6Verdict": "pending",
            "p6Analysis": "尚无本快照独立完整解题轨迹。",
            "simpleSolutionSuffices": False,
            "verdict": "pending",
            "actualDifficulty": "困难",
            "featureKinds": ["多模块整合", "关键设计取舍", "复杂技术关注点"],
            "necessaryFiles": [c[0] for c in changes[:5]],
            "reason": "待独立复核者按题面与源码填写，出题者不预填通过。",
            "designDecisionAnalysis": "待独立复核者填写。",
            "shortcutAnalysis": "待独立复核者填写。",
            "baselineCapability": "absent",
            "log": "independent.md",
        },
    }


tasks = []

tasks.append(task(
    "gen-01",
    "同一最低潮拍干东西探沟并处理西坝夺流",
    "0-1。wetSet 从外海无限连通，无水量守恒，无照片对象。不依赖其他题。",
    "我不要两张不同潮时的照片来凑齐，档案里这两张必须标同一个潮时，照片上的水线还得和那一拍地图上的干湿一致",
    "等待最低潮，开西坝，查看东西低地是否同时干出。",
    "格子只按表定潮高与连通变湿，无照片、无有限退水通量，开坝后低地仍可在最低潮干出。",
    "同一最低潮两张探沟照片，水线与该拍地图一致；存在让东沟仍退干净的切口或回填时机。",
    [
        ("多模块整合", "照片上的水线还得和那一拍地图上的干湿一致", "开坝改通道、潮时、地图干湿与档案照片必须同一拍。"),
        ("关键设计取舍", "西坝挖开能抽干西沟，可抽走的水正是东沟用来退下去的那一股，东沟就会留一层", "无限海常规湿集不会出现夺流薄层，分流本构会改变哪一铲仍让东沟干。"),
        ("复杂技术关注点", "把西坝填回去东沟又能干", "回填时机与拍照潮时耦合。"),
    ],
    [
        ("对照里不挖时东沟能干，挖西坝后东沟多留一薄层", "有限退水通量被西切口分走", "无限海湿集在最低潮仍让东沟干"),
        ("档案里这两张必须标同一个潮时", "禁止用两个潮时凑两张干照片", "西沟最低潮拍、东沟下一最低潮再拍"),
    ],
    {
        "tension": "已定：同潮两张照片；水线随该拍地图；对照给出夺流薄层与填回恢复。基线无限海。最强常规：wetSet+照片打 tick。剩余：退水在切口如何分流。",
        "baselineReuse": "HEIGHTS、wetSet、cutSilt、fillChannel。无通量、无照片。",
        "simplestApproach": "每拍用现有湿集拍照并写 tick。无限海使对照中的薄层不会出现，同潮两张干照片在最低潮自动成立，夺流目标消失。",
        "remainingDecision": "有限退水通量在西切口是按口门宽度连续分成，还是过宽度阈值才改东沟退水。两种都能守恒，却让「还能让东沟退干净的那一铲」落在不同格子。",
        "options": [
            {"approach": "按切口宽度比例分流退水通量", "validWhen": "潮坪退水可测、切口宽度可知", "cost": "浅铲也会分走东沟退水，可能永远没有同潮双干"},
            {"approach": "只有切口宽度达到阈值才改东沟退水", "validWhen": "淤塞坝有可量宽度", "cost": "浅铲被忽略，对照要求的薄层可能只在正中深铲出现"},
        ],
        "choice": "用对照标定分流：正中深铲产生薄层，偏侧浅铲仍可双干；回填恢复东沟退水。",
        "correctnessImpact": "同潮两张照片的水线与地图一致；存在仍让东沟干的切口。",
        "counterexample": {
            "steps": "最低潮不挖，东沟干；在西坝正中开挖后再等到最低潮；再填回。",
            "expected": "开挖后东沟留薄层，两张同潮照片西干东湿；填回后下一最低潮可双干。",
            "wrongResult": "无限海仍双干，或任何浅铲都让东沟留水且没有回填恢复。",
            "constraintQuote": "西坝挖开能抽干西沟，可抽走的水正是东沟用来退下去的那一股，东沟就会留一层",
            "whyRoutineFixFails": "现有 wetSet 没有可分的退水通量，补照片标签也造不出薄层。必须引入未写明的分流本构，切口位置才会改变东沟是否能干。",
        },
    },
    [
        ("src/features/coast/lib/flood.ts", "export function wetSet(doc: Expedition, height: number): Set<string> {"),
        ("src/features/survey/model/dig.ts", "if (!cell || cell.trueKind !== 'channel') return { doc, error: '脚下不是新开的槽。' };"),
        ("src/features/tide/model/cycle.ts", "export const HEIGHTS = [0, 1, 2, 3, 3, 2, 1, 0] as const;"),
    ],
    [
        ("src/features/coast/lib/ebb.ts", "add", "有限退水通量与切口分流。"),
        ("src/features/archive/model/photos.ts", "add", "同潮双沟照片与水线。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "显示探沟水线与拍照格。"),
        ("src/features/survey/model/dig.ts", "modify", "开坝回填改通量而不只改连通。"),
        ("src/features/tide/ui/TidePanel.tsx", "modify", "最低潮允许快门。"),
        ("src/app/useExpedition.ts", "modify", "拍照、开坝与湿集一次提交。"),
    ],
    "只给湿集打照片标签没有夺流；只改 flood 没有档案同潮约束；旁置页绕过现有开坝。",
    [
        {"kind": "normal", "steps": "不挖，最低潮拍东西沟。", "expected": "两张同潮干照片，水线与地图一致。"},
        {"kind": "boundary", "steps": "西坝正中开挖后再拍，然后回填再拍。", "expected": "开挖后东沟薄层；填回后可再同潮双干。"},
    ],
))

tasks.append(task(
    "gen-02",
    "板车吃水随载重与陶碗吸水决定西槽能否通过",
    "0-1。无板车、无吃水，pack 只在陆地计负重。不依赖其他题。",
    "陶碗溅到水会再吸一担，湿了再装和干着装不是同一吃水",
    "尝试把碗和门楣装进背包走回营地。",
    "只有背囊格与陆地负重上限，无板车，无西槽吃水，碗不会吸水。",
    "存在把碗和门楣都送回营的装车顺序，西槽能否通过与当时车上东西一致。",
    [
        ("多模块整合", "西槽过得去过不去要和当时板车上的东西对得上", "潮高、通道、车上担数与档案卸货必须同一趟。"),
        ("关键设计取舍", "湿了再装和干着装不是同一吃水", "吸水入账时刻会改变潮时四西槽那一格过不过得去。"),
        ("复杂技术关注点", "板车还在水里时再装一件，吃水马上变，这一段路还能不能走也跟着变", "中途装载改变正在走的通道。"),
    ],
    [
        ("先装门楣再去拿碗，到潮时四西槽会差一格过不去", "顺序改变到达西槽时的吃水", "空车吃水把整段路标成可走"),
        ("回到营地卸货时档案里的担数也要是这一趟实际拉过的", "档案担数不是出发预估", "按空车或最大载重写档案"),
    ],
    {
        "tension": "已定：吃水随担数；中途再装改变本段能否走；湿装干装不同吃水；西槽与车上东西一致。最强常规：出发总重算一次吃水寻路。剩余：溅水吸水何时入账。",
        "baselineReuse": "pack 负重、西侧通道格子、HEIGHTS。无板车吃水。",
        "simplestApproach": "用出发时总重算吃水再寻路。中途再装与湿干差被抹掉，潮时四西槽对照失败。",
        "remainingDecision": "碗溅水吸的一担是在装上板车那一拍入账，还是碗还在潮水里就持续入账。",
        "options": [
            {"approach": "装车那一拍按当时干湿一次入账", "validWhen": "溅水发生在装车前可观察", "cost": "装上车后继续泡在水里不再加重，可能低估吃水"},
            {"approach": "只要碗还在湿区就每拍吸到上限一担", "validWhen": "板车可停在湿格", "cost": "在湿槽里等待会超重，可能卡死本可干装通过的顺序"},
        ],
        "choice": "装车拍按干湿入账，之后不再持续吸水，但中途再装立即改吃水。",
        "correctnessImpact": "干装与湿装在西槽差一格；档案担数为实际拉过。",
        "counterexample": {
            "steps": "先装门楣去拿碗，途经西槽；对比先拿干碗再装门楣；再对比碗先溅湿再装。",
            "expected": "先门楣后碗在潮时四过不了西槽；湿装比干装多一担。",
            "wrongResult": "空车吃水整段可走，或湿干装吃水相同。",
            "constraintQuote": "湿了再装和干着装不是同一吃水",
            "whyRoutineFixFails": "一次出发总重寻路是常规载重规划，无法表达中途再装和溅水入账时刻。题面没有写死入账时刻，选错会让西槽对不上车上东西。",
        },
    },
    [
        ("src/features/gear/lib/pack.ts", "export function weightCap(doc: Expedition): number {"),
        ("src/features/gear/model/kit.ts", "{ id: 'crate', name: '板条箱', role: 'crate', durability: 12, place: 'camp' },"),
        ("src/features/coast/lib/path.ts", "export function canStep(doc: Expedition, to: Point, height: number): boolean {"),
    ],
    [
        ("src/features/gear/model/cart.ts", "add", "板车载重、吃水与吸水入账。"),
        ("src/features/coast/lib/path.ts", "modify", "西槽通行读取当时吃水。"),
        ("src/features/gear/ui/GearPanel.tsx", "modify", "装车顺序与湿干状态。"),
        ("src/features/archive/model/records.ts", "modify", "卸货担数为实际拉过。"),
        ("src/features/tide/model/cycle.ts", "modify", "潮时四与吃水对照。"),
        ("src/app/useExpedition.ts", "modify", "中途装载立即改通行。"),
    ],
    "只改 weightCap 没有吃水与通道；只在地图禁西槽没有湿干差；不改 archive 则担数可作假。",
    [
        {"kind": "normal", "steps": "干碗与门楣按能过西槽的顺序装车回营。", "expected": "两件进营，档案担数相符。"},
        {"kind": "boundary", "steps": "先装门楣再拿碗经过潮时四西槽；另一次碗先溅湿再装。", "expected": "前者西槽差一格；湿装更吃水。"},
    ],
))

exec(Path(__file__).with_name("_tasks_rest.py").read_text())
