tasks.append(task(
    "gen-03",
    "退潮分段拍摄北墙砌缝图并点亮下一处勘探",
    "0-1。paintShown 一次改格，无分段快门、无湿缝视差。不依赖其他题。",
    "水膜会让湿段的缝看起来比干段宽出一格",
    "细探花砖后查看北墙显示。",
    "线索直接把格子改成砌体，无照片接图。",
    "一张缝图点亮正确勘探点；档案能说明每条缝的快门潮位和干湿。",
    [
        ("多模块整合", "点在档案上的一条缝，要能说明它来自哪一段、按下快门时潮位多高、墙面当时湿不湿", "快门潮位、墙面干湿、缝图与解锁同一条缝。"),
        ("关键设计取舍", "湿段和干段接上以后，下一处勘探点不能指到沙坎上", "视差改正方式会把接缝处那一格改到沙坎或真墙。"),
        ("复杂技术关注点", "三段不是同时拍的，中间潮位还在掉", "非同时快门，墙面干湿在变。"),
    ],
    [
        ("每一段开拍时墙面还在滴水", "湿缝视差必须进入接图", "把三段看见的缝直接拼成一张图点亮沙坎"),
        ("用来点亮下一处勘探", "缝图改变档案目标", "接图不改地图目标"),
    ],
    {
        "tension": "已定：三段非同时；湿缝看起来宽一格；只要一张能改地图的缝图；档案记录快门潮位与干湿。最强常规：看见的缝直接写入一张图。剩余：湿段视差如何投影回干墙砌体。",
        "baselineReuse": "shownKind、markTarget、HEIGHTS。无快门。",
        "simplestApproach": "每段拍完把像素缝写进同一张图。湿段宽一格会把目标指到沙坎。",
        "remainingDecision": "湿段按水膜厚度做几何改正，还是按该段快门潮位把湿缝投影回干砌体。",
        "options": [
            {"approach": "用水膜厚度把湿缝内收一格再接干段", "validWhen": "水膜与潮位相关且可标定", "cost": "半干段厚度不定，可能接过头"},
            {"approach": "用快门潮位把湿缝投影到干墙坐标系再接", "validWhen": "每段有潮位戳", "cost": "潮位与水膜不是同一坐标，投影选错仍会偏到沙坎"},
        ],
        "choice": "每段用自己的快门潮位投影到干砌体再接；档案保留段号、潮位、干湿。",
        "correctnessImpact": "下一处勘探不落在沙坎；点开缝能回到快门状态。",
        "counterexample": {
            "steps": "西段已干、中段仍湿时接图并点亮目标。",
            "expected": "目标落在真墙，档案能说明中段快门潮位和湿。",
            "wrongResult": "湿缝直接拼接把目标指到沙坎。",
            "constraintQuote": "湿段和干段接上以后，下一处勘探点不能指到沙坎上",
            "whyRoutineFixFails": "把看见的缝直接拼进一张图是常规拼图，题面未指定视差改正，选错会点亮沙坎。",
        },
    },
    [
        ("src/app/useExpedition.ts", "for (const wall of wallFixes(result.relic)) next = paintShown(next, wall.x, wall.y, 'masonry');"),
        ("src/features/coast/model/grid.ts", "export function paintShown(doc: Expedition, x: number, y: number, kind: Kind): Expedition {"),
        ("src/features/archive/lib/clues.ts", "export function wallFixes(relic: Relic): Point[] {"),
    ],
    [
        ("src/features/survey/lib/mosaic.ts", "add", "分段快门与湿缝投影。"),
        ("src/features/survey/ui/SurveyPanel.tsx", "modify", "三段拍摄入口。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "叠绘缝图。"),
        ("src/features/archive/model/records.ts", "modify", "缝的潮位干湿与解锁。"),
        ("src/features/tide/ui/TideGauge.tsx", "modify", "快门读取当时潮位。"),
        ("src/app/useExpedition.ts", "modify", "停止一次 paintShown 覆盖，改为缝图解锁。"),
    ],
    "只改 paintShown 没有分段快门；只在档案加图没有视差；不改 tide 则没有快门潮位。",
    [
        {"kind": "normal", "steps": "三段都已干时接图。", "expected": "缝图点亮真墙。"},
        {"kind": "boundary", "steps": "中段仍湿、西段已干时接图。", "expected": "目标不落沙坎；档案记录中段为湿。"},
    ],
))

tasks.append(task(
    "gen-04",
    "用倾斜测深杆判断门楣下一拍是否上水",
    "0-1。无测深，潮高只有 HEIGHTS。不依赖其他题。",
    "杆会顺流倾斜，读到的长度不是静水深度",
    "查看潮汐水尺并等待，决定是否搬走门楣。",
    "只有表定整数潮高，无测深杆，无壅水。",
    "档案中下一拍会不会上水与那一次测深的杆、流向、通道一致，门楣去留一致。",
    [
        ("多模块整合", "搬走或留下门楣也要跟这一判断一致，地图上的门楣位置不能各写各的", "测深、通道、门楣去留与档案同一判断。"),
        ("关键设计取舍", "东口收窄之后水面还会壅高一格", "倾斜改正与壅高如何合成会改变下一拍是否上水。"),
        ("复杂技术关注点", "杆还插在水里的时候我可能去开另一处坝，流向和杆的倾斜都会变", "开坝改变正在进行的测深。"),
    ],
    [
        ("读到的长度不是静水深度", "不能把杆长当水深", "按杆长提前搬走仍干着的门楣"),
        ("请让档案里「下一拍会不会上水」跟写下它的那一次测深用的杆、流向和通道对得上", "判断绑定那一次测深现场", "开坝后用新读数冒充开坝前判断"),
    ],
    {
        "tension": "已定：杆长不是静水深度；收窄壅高一格；杆在水里时可开坝；档案判断与那一次杆/流向/通道一致。最强常规：杆长当水深或只用表定潮高。剩余：倾斜改正与壅高如何合成。",
        "baselineReuse": "HEIGHTS、wetSet、cutSilt、门楣格子。无测深。",
        "simplestApproach": "杆长当水深或只用 HEIGHTS。对照里会过早搬走或漏掉壅水。",
        "remainingDecision": "铅直水深由杆长和流向夹角反算，壅高用口门宽度经验式，还是用当时湿网自由面。",
        "options": [
            {"approach": "夹角反算铅直深度再加口门壅高", "validWhen": "流向与杆长可测", "cost": "经验壅高与湿网自由面可能差一格"},
            {"approach": "用当时湿网在测点的自由面作为下一拍输入", "validWhen": "湿网已含收窄", "cost": "杆的倾斜读数可能被丢掉，题面要求读数进入判断"},
        ],
        "choice": "夹角反算静水深度，壅高取湿网自由面与静水之差，二者相加判断下一拍。",
        "correctnessImpact": "门楣去留与该次测深现场一致；开另一坝后新读数是另一次判断。",
        "counterexample": {
            "steps": "东口倾斜测深后判断门楣；再开另一坝，杆仍在水里。",
            "expected": "第一次判断与当时杆、流向、通道一起留在档案；门楣按该判断去留。",
            "wrongResult": "按杆长搬走仍干的门楣，或开坝后用新读数改写第一次判断。",
            "constraintQuote": "东口收窄之后水面还会壅高一格",
            "whyRoutineFixFails": "表定潮高和杆长当水深都是常规一次读数，题面未规定倾斜与壅高如何合成，选错会让门楣去留与通道对不上。",
        },
    },
    [
        ("src/features/tide/ui/TidePanel.tsx", "表定潮高，不含风暴增水。海水只从外海沿通道与低地推进。"),
        ("src/features/archive/model/records.ts", "place: { x: 5, y: 6 },"),
        ("src/features/survey/model/dig.ts", "if (!cell || cell.trueKind !== 'silt') return { doc, error: '脚下不是淤塞坝。' };"),
    ],
    [
        ("src/features/tide/lib/sounding.ts", "add", "杆倾斜与壅高合成。"),
        ("src/features/tide/ui/SoundingPanel.tsx", "add", "下杆、读数与流向。"),
        ("src/features/gear/model/kit.ts", "modify", "门楣去留读取测深判断。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "显示测点与门楣。"),
        ("src/features/archive/model/records.ts", "modify", "保存那一次杆、流向、通道。"),
        ("src/app/useExpedition.ts", "modify", "开坝时若杆仍在则开始新的测深。"),
    ],
    "只加一个水深数字没有倾斜；只改门楣没有档案现场；不改 dig 则开坝不会改变正在测的流向。",
    [
        {"kind": "normal", "steps": "开阔水面测深，无收窄。", "expected": "判断接近表定潮高，门楣去留一致。"},
        {"kind": "boundary", "steps": "东口倾斜测深后开另一坝，杆仍在。", "expected": "第一次判断不被新读数冒充；壅高计入。"},
    ],
))

tasks.append(task(
    "gen-05",
    "墙上水尺木兼护壁并在拆木后继续当尺",
    "0-1。crate 只加负重，无墙尺、无颜料。不依赖其他题。",
    "请让我在拆的当下交出这一潮剩下时段会不会淹到颜料，并把那根木在背包里继续当尺用",
    "查看工具列表，尝试拆墙边木料装箱。",
    "只有探针、镐、板条箱，无水尺木，无颜料。",
    "拆木当时给出剩余时段颜料风险；背包木继续当尺；拆前结论对当时墙刻度。",
    [
        ("多模块整合", "拆之前写下的颜料结论，要和当时墙上的刻度对得上", "护壁、背包尺、井、颜料档案同一根木。"),
        ("关键设计取舍", "背包里那根木的零点还停在钉墙上时的高度", "拆后零点留在墙高还是跟井走，会让半潮颜料差一格。"),
        ("复杂技术关注点", "拆完墙上没了尺，这一潮还没走完，我就不能再读颜料有没有被淹过", "拆木发生在潮时中途。"),
    ],
    [
        ("不拆又装不下碗", "木料同时是尺和装箱条件", "留尺则碗无法装箱"),
        ("营地静水井还在走，墙上原来的刻度已经不在原位", "井与墙刻度在拆后错位", "拆后只用井改写拆前颜料"),
    ],
    {
        "tension": "已定：拆才能装箱；拆的当下交剩余时段颜料风险；木在背包继续当尺；零点停在钉墙高度；拆前结论对当时墙刻度。最强常规：拆时用 HEIGHTS 写死风险之后只用井。剩余：背包尺零点如何继续读。",
        "baselineReuse": "crate 负重、HEIGHTS。无尺、无颜料。",
        "simplestApproach": "拆时记录当前潮高当颜料结论，之后读井。拆后半潮差一格，拆前结论被井改写。",
        "remainingDecision": "背包木继续读数时零点钉在拆时墙高，还是把井的滞后当作新零点。",
        "options": [
            {"approach": "零点钉在拆时墙刻度，背包木相对该零点读拍岸", "validWhen": "拆时墙刻度已采样", "cost": "与井曲线差一格，拆后颜料可能偏高"},
            {"approach": "拆后改跟井走", "validWhen": "井一直有读数", "cost": "会让拆前墙刻度结论对不上当时的墙"},
        ],
        "choice": "拆前结论冻结墙刻度；拆后背包木用钉墙零点继续读，井只作对照不回写拆前。",
        "correctnessImpact": "能装箱同时交剩余时段风险；拆前颜料不被井改写。",
        "counterexample": {
            "steps": "潮时中途拆尺装箱，井比墙慢一格；再等半潮。",
            "expected": "拆时交出剩余风险；拆前结论仍对墙刻度；拆后用背包木读。",
            "wrongResult": "不拆装不下碗，或拆后用井改写拆前颜料。",
            "constraintQuote": "背包里那根木的零点还停在钉墙上时的高度",
            "whyRoutineFixFails": "写死当前潮高再改读井是常规换传感器，题面要求零点停在钉墙高度，跟井走会破坏拆前结论。",
        },
    },
    [
        ("src/features/gear/model/kit.ts", "{ id: 'crate', name: '板条箱', role: 'crate', durability: 12, place: 'camp' },"),
        ("src/features/gear/lib/pack.ts", "return crate ? 3 : 0;"),
        ("src/features/tide/ui/TideGauge.tsx", "<section className=\"tide-gauge\" aria-label=\"潮汐水尺\">"),
    ],
    [
        ("src/features/survey/model/shoring.ts", "add", "水尺木身份与拆时剩余淹没。"),
        ("src/features/tide/lib/staffCarry.ts", "add", "背包尺零点与拆后读数。"),
        ("src/features/gear/model/kit.ts", "modify", "木料同时进入装箱。"),
        ("src/features/archive/model/records.ts", "modify", "拆前颜料对墙刻度。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "墙上有尺/无尺。"),
        ("src/app/useExpedition.ts", "modify", "拆木同时提交风险、背包尺和装箱。"),
    ],
    "只给 crate 改名没有零点；只改水尺面板没有护壁；不改 archive 则拆前颜料可被井覆盖。",
    [
        {"kind": "normal", "steps": "低潮未淹颜料时拆木装箱。", "expected": "碗可装，拆时结论未毁。"},
        {"kind": "boundary", "steps": "潮时中途拆木，井慢一格，再等半潮。", "expected": "拆前结论对墙；拆后用背包木，不跟井回写。"},
    ],
))

tasks.append(task(
    "gen-06",
    "涨潮前记录脚印并避开踩踏完成回营",
    "0-1。无脚印对象，无记录耗时。不依赖其他题。",
    "踩过的不能再当成没被踩过的完整脚印，没踩到的涨潮后也会消失",
    "尝试在涨潮前走回营地并查看地图。",
    "无脚印，等待高潮只淹没低地，无档案点回脚印。",
    "碗回营且至少一枚完整脚印在档案可点回；未画的涨潮后从地图消失。",
    [
        ("多模块整合", "并且它的位置还能在地图上点回", "路径、潮时擦除与档案脚印同一枚。"),
        ("关键设计取舍", "若先把脚印全部画完再走，会错过回营窗口", "画一枚占用的时间会决定能否既记录又回营。"),
        ("复杂技术关注点", "涨潮冲掉之后，没来得及画进档案的脚印不能再出现在地图上", "擦除不可补画。"),
    ],
    [
        ("至少留一枚完整脚印在档案里", "完整脚印不得被踩过", "踩过后再画成完整"),
        ("若先走，被踩的那一枚不能再画成完整", "踩踏改变可记录集合", "先走再把踩过的画成完整"),
    ],
    {
        "tension": "已定：踩过非完整；未踩涨潮消失；至少一枚完整进档案可点回；先全画错过窗口。最强常规：先全画或先走。剩余：画一枚占用几个潮时/步数。",
        "baselineReuse": "移动、washAway、营地卸货。无脚印。",
        "simplestApproach": "画脚印不耗时则先全画仍能回营，对照失败。",
        "remainingDecision": "记录一枚脚印占用 0 拍、1 拍还是与站位勘察相同的工作拍。",
        "options": [
            {"approach": "画一枚占用一个潮时", "validWhen": "窗口以潮时计", "cost": "窗口两拍时只能先画一枚"},
            {"approach": "画一枚占用若干步但不推进潮时", "validWhen": "步数预算独立于潮时", "cost": "可能仍赶得及全画，削弱对照"},
        ],
        "choice": "画一枚推进一个潮时，迫使在记录与回营之间取舍。",
        "correctnessImpact": "只能留下部分完整脚印；未画者涨潮后消失。",
        "counterexample": {
            "steps": "四枚脚印，窗口两拍，先全画或先走。",
            "expected": "先全画错过回营；先走则踩过的非完整，未画的涨潮消失，仍至少一枚完整进档案。",
            "wrongResult": "画脚印不耗时从而全画且回营，或涨潮后补画未记录脚印。",
            "constraintQuote": "若先把脚印全部画完再走，会错过回营窗口",
            "whyRoutineFixFails": "不耗时的标记是常规笔记，题面未给出画一枚的耗时，该参数决定对照是否成立。",
        },
    },
    [
        ("src/features/coast/lib/path.ts", "export function stepTo(doc: Expedition, to: Point, height: number): Expedition | null {"),
        ("src/features/gear/model/kit.ts", "return flooded(relic.place.x, relic.place.y) ? { ...relic, place: 'lost' } : relic;"),
        ("src/features/archive/ui/ArchivePanel.tsx", "<h3>出土线索</h3>"),
    ],
    [
        ("src/features/coast/model/prints.ts", "add", "脚印、踩踏与涨潮擦除。"),
        ("src/features/survey/lib/recordPrint.ts", "add", "记录耗时。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "画出脚印与踩踏。"),
        ("src/features/archive/model/records.ts", "modify", "完整脚印点回。"),
        ("src/features/gear/ui/GearPanel.tsx", "modify", "回营窗口与碗。"),
        ("src/app/useExpedition.ts", "modify", "移动踩踏、记录推进潮时。"),
    ],
    "只在地图画装饰脚印没有耗时；只改 archive 没有踩踏；不推进潮时则先全画仍能回营。",
    [
        {"kind": "normal", "steps": "窗口充足，先画一枚远离路线的脚印再回营。", "expected": "碗进营，该枚完整可点回。"},
        {"kind": "boundary", "steps": "窗口只够画一枚或回营二选一。", "expected": "不能全画且回营；未画者涨潮后消失。"},
    ],
))

tasks.append(task(
    "gen-07",
    "板条箱在筏与负重之间切换并决定门楣位置",
    "0-1。crate 只加负重 +3，无漂流。不依赖其他题。",
    "中途若把箱从筏改回背包，门楣会沉到当时那一格，下一拍可能被冲走",
    "把超重门楣装进背包尝试回营。",
    "门楣超重则无法入包，crate 只加陆地负重，无筏。",
    "门楣进营；地图筏、背包负重、档案位置来自同一次选择。",
    [
        ("多模块整合", "请让地图上的筏、背包里的负重和档案里门楣的位置来自同一次选择", "角色切换同时改通道上的筏、负重和档案。"),
        ("关键设计取舍", "当了筏就不能再给背包加负重", "角色互斥；切换时刻的水动力决定沉在哪一格。"),
        ("复杂技术关注点", "已经漂过一段之后再改回背包，门楣沉下去的位置必须是改的那一拍的水面和通道", "不能按出发角色重算整段。"),
    ],
    [
        ("筏的吃水跟门楣在上面有没有关", "吃水随载荷", "空筏吃水走完全程"),
        ("我只要门楣进营", "最终位置必须是营地", "沉在途中被冲走仍算完成"),
    ],
    {
        "tension": "已定：当筏无负重加成；改回背包则门楣沉在当时格；位置用改的那一拍水面和通道。最强常规：整段用出发角色模拟。剩余：切换是否瞬时沉没。",
        "baselineReuse": "crate 负重、wetSet、washAway。无筏。",
        "simplestApproach": "出发定为筏则整段漂流。中途改角色被忽略或整段重算。",
        "remainingDecision": "角色切换时门楣立刻沉在当前格，还是有一拍卸货延迟。",
        "options": [
            {"approach": "切换当拍立刻按当时湿网沉降", "validWhen": "卸货可瞬间完成", "cost": "可能沉在仍可走的格，下一拍才冲走"},
            {"approach": "卸货占用一拍，门楣继续按筏吃水漂一格", "validWhen": "解绳需要时间", "cost": "可能多漂进冲走区或意外进营"},
        ],
        "choice": "切换当拍立刻沉降，位置用该拍水面和通道。",
        "correctnessImpact": "中途改角色不会按出发吃水重放；门楣进营或沉在切换格。",
        "counterexample": {
            "steps": "当筏漂过一段，潮时三改回背包。",
            "expected": "门楣在潮时三的水面通道上沉降；背包失去筏、恢复或不恢复负重按互斥规则。",
            "wrongResult": "按出发空筏吃水重算整段，或改角色后门楣仍漂。",
            "constraintQuote": "门楣沉下去的位置必须是改的那一拍的水面和通道",
            "whyRoutineFixFails": "出发时选定角色再模拟全程是常规载具模式，题面未写切换是否瞬时，选错会让沉降格与当时通道不一致。",
        },
    },
    [
        ("src/features/gear/lib/pack.ts", "return crate ? 3 : 0;"),
        ("src/features/gear/model/kit.ts", "export function washAway(doc: Expedition, flooded: (x: number, y: number) => boolean): Expedition {"),
        ("src/features/coast/lib/flood.ts", "if (cell.trueKind === 'sea' || cell.trueKind === 'channel') return true;"),
    ],
    [
        ("src/features/gear/model/raft.ts", "add", "箱/筏角色与吃水。"),
        ("src/features/coast/lib/drift.ts", "add", "切换当拍的沉降。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "画筏与沉没门楣。"),
        ("src/features/gear/ui/GearPanel.tsx", "modify", "角色切换与负重互斥。"),
        ("src/features/archive/model/records.ts", "modify", "门楣位置与选择。"),
        ("src/app/useExpedition.ts", "modify", "切换、等待与流失一次提交。"),
    ],
    "只给 crate 加 float 布尔没有切换沉降；只改 washAway 没有负重互斥；不改地图则筏与档案分叉。",
    [
        {"kind": "normal", "steps": "当筏把门楣漂回营，不中途改角色。", "expected": "门楣进营，背包无负重加成。"},
        {"kind": "boundary", "steps": "漂过一段后改回背包。", "expected": "门楣沉在切换那一拍的格，不按出发吃水重算。"},
    ],
))

tasks.append(task(
    "gen-08",
    "把古盐层与本次探险湿干分开并用来点亮下一处",
    "0-1。无盐层计数，等潮与开坝不记湿干。不依赖其他题。",
    "请把「发掘前的古盐层」和「这一次探险造成的湿干」分开写进档案",
    "细探花砖，等待潮时，查看档案。",
    "只有线索文字，无盐层，等潮不增加层数。",
    "古层与新层分开；开东口多出来的湿不计入古层；古层点亮下一处。",
    [
        ("多模块整合", "古层数要用来点亮下一处勘探，发错了会把沙坎当砌体", "潮时、开坝、盐层与解锁同一计数。"),
        ("关键设计取舍", "花砖在水边连续湿了半个潮时、以及我走过溅起的一下，肉眼都看得到水", "何种接触算一次探险湿干会让古层差 1。"),
        ("复杂技术关注点", "中途挖开东口让它在本不该上水的潮时又湿了一次，古层数不能把这一次算进去", "开坝制造的湿必须记入本次而非古层。"),
    ],
    [
        ("不开坝只等一个完整潮，花砖只多一层新盐，古层数应比总层数少一", "完整潮一次湿干记入本次", "把总层数当古层点亮沙坎"),
        ("古层数不能把这一次算进去", "开坝额外湿是本次", "开东口后古层 +1"),
    ],
    {
        "tension": "已定：看见的是总层；要分古层与本次；完整潮对照 +1 本次；开东口额外湿不入古层；古层点亮下一处。最强常规：每拍潮湿 +1。剩余：溅湿和半潮水边湿是否计层。",
        "baselineReuse": "wait、cutSilt、markTarget。无盐层。",
        "simplestApproach": "湿了就加层。脚步溅湿会吃掉古层。",
        "remainingDecision": "一次探险湿干按整格上水边沿计数，还是连续湿润超过半潮也计一次。",
        "options": [
            {"approach": "整格由干变湿的边沿计一次", "validWhen": "湿集可逐拍比较", "cost": "半潮停在水边但不改格则不计，对照里水边半潮湿可能被漏"},
            {"approach": "连续处于湿润达到半潮再计一次", "validWhen": "可累计湿润拍数", "cost": "脚步溅湿若持续也会计层，古层被吃掉"},
        ],
        "choice": "整格干湿边沿计本次层，溅湿不计，半潮水边若从未改变格子则另用累计湿润补一次，但溅湿单独排除。",
        "correctnessImpact": "完整潮古层=总层-1；开东口只加本次；下一处不是沙坎。",
        "counterexample": {
            "steps": "不开坝等一个完整潮，再开东口多湿一次，途经溅湿。",
            "expected": "本次两层，古层不变，下一处不落沙坎。",
            "wrongResult": "溅湿计入使古层少 1 并点亮沙坎，或开东口计入古层。",
            "constraintQuote": "花砖在水边连续湿了半个潮时、以及我走过溅起的一下，肉眼都看得到水",
            "whyRoutineFixFails": "每拍潮湿加一是常规计数，题面未规定溅湿与半潮水边哪一种算层，选错会把沙坎当砌体。",
        },
    },
    [
        ("src/features/archive/model/records.ts", "clue: '北墙并不是滩沙，两格砌体被淤泥盖住。下一处看东厢。',"),
        ("src/app/useExpedition.ts", "const washed = washAway({ ...doc, tick }, (x, y) => isWet({ ...doc, tick }, x, y, water));"),
        ("src/features/survey/model/dig.ts", "if (!holding(doc, 'pick')) return { doc, error: '开坝要装备镐。' };"),
    ],
    [
        ("src/features/archive/lib/salt.ts", "add", "总层、本次湿干与古层。"),
        ("src/features/archive/ui/ArchivePanel.tsx", "modify", "显示古层与本次。"),
        ("src/features/coast/lib/flood.ts", "modify", "提供干湿边沿给计数。"),
        ("src/features/survey/model/dig.ts", "modify", "开坝额外湿记入本次。"),
        ("src/features/coast/model/grid.ts", "modify", "古层点亮目标而非沙坎。"),
        ("src/app/useExpedition.ts", "modify", "等待与开坝更新盐层分账。"),
    ],
    "只在档案写一个层数没有分账；只改 flood 没有解锁；溅湿与半潮不加区分则对照失败。",
    [
        {"kind": "normal", "steps": "不开坝等一个完整潮。", "expected": "本次 +1，古层 = 总层 - 1。"},
        {"kind": "boundary", "steps": "再开东口并走过溅湿。", "expected": "开坝湿入本次；溅湿不吃古层；下一处非沙坎。"},
    ],
))

tasks.append(task(
    "gen-09",
    "用沙丘叠标木桩在没顶后找回东坝坝肩",
    "0-1。无测站、无木桩。不依赖其他题。",
    "请让档案里「木桩指向的坝肩」对得上打桩那一拍的两座沙丘和潮高",
    "在沙丘与东坝之间走动并等待高潮。",
    "无叠标、无木桩，高潮只按高程淹没。",
    "没顶后仍能用木桩找回可站立开坝的坝肩，档案对打桩那一拍。",
    [
        ("多模块整合", "更高潮西沙丘没了之后，现场还要用这根木桩找回坝肩", "打桩潮位、沙丘沉降、地图站位与档案指向同一坝肩。"),
        ("关键设计取舍", "西沙丘本身在大潮里还会沉一格", "没顶后交会要不要扣沉降会差一格。"),
        ("复杂技术关注点", "涨潮后西沙丘先没，叠标线会偏，木桩还在", "一个测站消失后仍须找回。"),
    ],
    [
        ("找回的格子必须能站上去继续开坝或回填", "找回格可工作", "指到没顶沙丘顶"),
        ("也不能指到外海里的格子上", "指向不得落海", "视线延长进海"),
    ],
    {
        "tension": "已定：两丘叠标打桩；西丘先没且会沉一格；没顶后用木桩找回；找回格可开坝；档案对打桩那一拍。最强常规：打桩时写死目标格。剩余：没顶后交会是否扣除西丘沉降。",
        "baselineReuse": "沙丘格子、cutSilt、HEIGHTS。无木桩。",
        "simplestApproach": "打桩写死东坝格。西丘没顶后现场无法用木桩重新交会，沉降被忽略。",
        "remainingDecision": "后方交会是否从打桩高程扣除西丘沉降。",
        "options": [
            {"approach": "用木桩与仍露出的东丘交会，并扣除西丘沉降一格", "validWhen": "东丘仍露出、沉降已知", "cost": "沉降若未发生会指偏"},
            {"approach": "只做平面交会不扣沉降", "validWhen": "沙丘高程不变", "cost": "题面写明会沉一格，可能指到水下沙丘顶"},
        ],
        "choice": "没顶后用木桩与东丘交会并扣除打桩以来的西丘沉降。",
        "correctnessImpact": "找回格可站上去开坝；档案仍对打桩那一拍的两丘和潮高。",
        "counterexample": {
            "steps": "低潮叠标打桩，等到西丘没顶并沉降后再找回。",
            "expected": "站到东坝可开坝；不指沙丘顶或外海。",
            "wrongResult": "写死格在沉降后对不上现场木桩，或不扣沉降指到水下沙丘。",
            "constraintQuote": "西沙丘本身在大潮里还会沉一格",
            "whyRoutineFixFails": "打桩写死坐标是常规路标，题面要求没顶后仍用木桩找回，且未规定沉降是否进入交会，选错会指向不能开坝的格子。",
        },
    },
    [
        ("src/features/coast/model/grid.ts", "elevation: elevationOf(trueKind, y),"),
        ("src/features/survey/model/dig.ts", "if (!canWork(doc, at, height)) return { doc, error: '必须站在仍然干燥的淤塞上开坝。' };"),
        ("src/features/tide/model/cycle.ts", "return HEIGHTS[((tick % HEIGHTS.length) + HEIGHTS.length) % HEIGHTS.length];"),
    ],
    [
        ("src/features/survey/lib/range.ts", "add", "叠标、木桩与沉降交会。"),
        ("src/features/survey/ui/SurveyPanel.tsx", "modify", "打桩与找回。"),
        ("src/features/coast/ui/CoastMap.tsx", "modify", "沙丘、木桩与指向。"),
        ("src/features/archive/model/records.ts", "modify", "打桩那一拍的两丘和潮高。"),
        ("src/features/tide/ui/TidePanel.tsx", "modify", "没顶潮位。"),
        ("src/app/useExpedition.ts", "modify", "等待高潮时更新沉降并允许找回。"),
    ],
    "只标记一个目标格没有交会；只改 elevation 没有木桩；不改 archive 则打桩现场丢失。",
    [
        {"kind": "normal", "steps": "两丘可见时打桩并立即找回。", "expected": "指向东坝，可开坝。"},
        {"kind": "boundary", "steps": "西丘没顶并沉降后再找回。", "expected": "仍可站到东坝；不指沙丘顶或外海。"},
    ],
))

tasks.append(task(
    "gen-10",
    "退潮灌模并在开坝提前上水时仍取到模且不污染水井",
    "0-1。无灌注、无凝固。不依赖其他题。",
    "挖开西坝会让这道裂缝提早上一拍水",
    "尝试在北墙操作并等待回水。",
    "无灌模，开坝只改通道，无井污染。",
    "一次灌注取到模且稀泥不进井；模对灌注那一拍裂缝和潮时。",
    [
        ("多模块整合", "只要一次能取到模、又不会把稀泥灌进井里的灌注", "凝固、裂缝上水、营地井与档案同一过程。"),
        ("关键设计取舍", "凝固快慢跟泥里的盐和当时温度有关", "盐度随开坝淹没史变化时，原等候时间不再安全。"),
        ("复杂技术关注点", "挖了西坝仍按原等候时间灌，回水会提前冲模", "开坝改变灌注时序。"),
    ],
    [
        ("潮水若在未凝前进裂缝，模会冲掉，稀泥还可能流进营地那口井", "冲模与污染井是同一失败通道", "只救模却灌进井"),
        ("取出来的模要能在档案里对上灌注那一拍的裂缝和潮时", "模绑定灌注现场", "后来挖坝把已取模改成未凝"),
    ],
    {
        "tension": "已定：涨潮前须凝固；未凝进水则冲模并可能进井；挖西坝提早一拍上水；不要两套时间表；模对灌注拍。最强常规：固定等候 N 拍。剩余：盐度和温度如何改凝固时间。",
        "baselineReuse": "cutSilt、wait、camp 格子。无灌注。",
        "simplestApproach": "固定等两拍取模。挖坝后仍等两拍则冲模。",
        "remainingDecision": "开坝提高裂缝盐度后凝固是加快还是减慢，温度用表定潮时还是墙面温度。",
        "options": [
            {"approach": "盐度升高加快凝固，挖坝后可缩短等候但要更早避开井的回流", "validWhen": "盐度可从淹没史估计", "cost": "加快后若仍按原时刻灌可能在井回流时已经流动"},
            {"approach": "盐度升高减慢凝固，挖坝后必须改切口或放弃才能取模", "validWhen": "盐抑制凝结", "cost": "可能没有任何单次灌注同时满足取模与不进井"},
        ],
        "choice": "用对照标定：不挖时刚好凝；挖坝后盐度加快，须改灌注时刻使模凝在提前回水之前且不流入井。",
        "correctnessImpact": "存在一次同时取模且不进井的灌注；档案对灌注拍。",
        "counterexample": {
            "steps": "不挖西坝低潮灌注；另一次先挖西坝仍按原等候灌注。",
            "expected": "前者取到模；后者提前冲模。再求挖坝后仍成功的一次灌注时刻。",
            "wrongResult": "固定等候使挖坝后冲模且进井，或已取模被后来挖坝改成未凝。",
            "constraintQuote": "凝固快慢跟泥里的盐和当时温度有关",
            "whyRoutineFixFails": "固定等候是常规计时器，题面未给出盐温如何改凝固，选错无法同时取模且不进井。",
        },
    },
    [
        ("src/features/survey/model/dig.ts", "if (!cell || cell.trueKind !== 'silt') return { doc, error: '脚下不是淤塞坝。' };"),
        ("src/features/tide/model/cycle.ts", "export const HEIGHTS = [0, 1, 2, 3, 3, 2, 1, 0] as const;"),
        ("src/features/coast/model/grid.ts", "target: x === 3 && y === 3,"),
    ],
    [
        ("src/features/survey/lib/cast.ts", "add", "灌注、盐温凝固与冲模。"),
        ("src/features/survey/ui/SurveyPanel.tsx", "modify", "灌注与取模。"),
        ("src/features/coast/lib/flood.ts", "modify", "裂缝上水与流向井。"),
        ("src/features/archive/model/records.ts", "modify", "模对灌注潮时和裂缝。"),
        ("src/features/tide/ui/TidePanel.tsx", "modify", "回水时刻。"),
        ("src/app/useExpedition.ts", "modify", "开坝改凝固与井污染的同一次提交。"),
    ],
    "只加一个倒计时没有盐温；只改 flood 没有模对象；不改 archive 则灌注现场丢失。",
    [
        {"kind": "normal", "steps": "不挖西坝，低潮灌注并在回水前取模。", "expected": "取到模，井未污染。"},
        {"kind": "boundary", "steps": "先挖西坝仍按原等候灌注；再找挖坝后仍成功的一次。", "expected": "原等候冲模；存在另一次取模且不进井。"},
    ],
))

record = {
    "schemaVersion": 2,
    "projectSha256": HASH_P,
    "promptSha256": HASH_T,
    "userOverride": {
        "gen": 10,
        "feature": 0,
        "bug": 0,
        "note": "用户本次明确要求只10个0-1代码生成，不出 Feature 与 Bug。",
    },
    "checks": {
        "typecheck": {"status": "passed", "action": "npm run typecheck", "log": "logs/typecheck.log"},
        "build": {"status": "passed", "action": "npm run build", "log": "logs/build.log"},
        "structure": {"status": "passed", "action": "node check-cohesion.mjs jdk-051", "log": "logs/structure.log"},
        "dockerConfig": {"status": "passed", "action": "docker compose -p jdk051-saltgate config", "log": "logs/docker-config.log"},
        "dockerBuild": {"status": "passed", "action": "docker compose -p jdk051-saltgate build", "log": "logs/docker-build.log"},
        "dockerSmoke": {"status": "passed", "action": "启动 jdk051-saltgate 并请求首页与深链接", "log": "logs/docker-smoke.log"},
        "browserSmoke": {"status": "passed", "action": "浏览器走潮时、开坝、细探、装箱与流失", "log": "logs/browser.log"},
    },
    "projectReview": {
        "domain": "游戏图形与多媒体",
        "pureFrontend": "浏览器内用格子图、表定潮高和背包推进探险。持久化只有 localStorage 键 jdk051-saltgate，无业务后端。",
        "cohesion": "五个功能目录各自 model/lib/ui，跨目录只经 index。useExpedition 串联移动、等待、勘探、装箱与线索改图。淹没在 coast，潮高在 tide，开坝在 survey。",
        "capacityLog": "capacity.md",
        "responsibilities": {
            "coast": "海岸格子、过水连通、行走与地图绘制。",
            "tide": "表定潮高、周期相位与等待一个潮时。",
            "survey": "探针、开坝、回填与站位地层说明。",
            "gear": "工具耐久、背囊负重、营地卸货与被淹流失。",
            "archive": "出土线索、改图解锁与本地保存。",
        },
        "interactions": [
            {"from": "tide", "to": "coast", "steps": "等待潮时至高潮", "expected": "低地按连通上水", "observed": "高潮停积，潮坪与切开院落遗物流失", "log": "logs/interaction-1.log"},
            {"from": "survey", "to": "coast", "steps": "西坝开槽后等到高潮", "expected": "新通道进院", "observed": "格子变水道，院落遗物流失", "log": "logs/interaction-2.log"},
            {"from": "survey", "to": "archive", "steps": "细探花砖并卸货", "expected": "线索改图，营地一件", "observed": "档案1条，营地唱诗班花砖", "log": "logs/interaction-3.log"},
            {"from": "gear", "to": "archive", "steps": "装入花砖后营地卸货", "expected": "营地计数增加", "observed": "营地1件", "log": "logs/browser.log"},
            {"from": "tide", "to": "gear", "steps": "高潮未带走潮坪门楣", "expected": "流失", "observed": "流失含石门楣", "log": "logs/browser.log"},
        ],
    },
    "review": {
        "author": "author051",
        "reviewer": "reviewer051c",
        "independent": True,
        "verdict": "pending",
        "log": "independent.md",
    },
    "tasks": tasks,
    "promptBank": {
        "bankPath": "/Users/cool/.codex/visualizations/2026/11/27/01a21d4b-86ba-73a0-b1c4-477d380ae305/prompt_excerpt.txt",
        "beforeSha256": "7f464d080293dd4684b568621cf43841f5995422302f1f31220511d121149086",
        "beforeCount": 727,
        "ruleA": "换新目标后语义核对见 capacity.md；旧反演稿作废不入库。",
    },
}

prompt = Path("/Users/cool/work/self-project/solo/SoloSkill/jdk-051/jdk-051_提示词_1202.md").read_text()
proj = Path("/Users/cool/work/self-project/solo/SoloSkill/jdk-051")
for t in tasks:
    idx = int(t["id"].split("-")[1])
    body = None
    for line in prompt.splitlines():
        if line.startswith(f"{idx}. 【困难】"):
            body = line.split("【困难】", 1)[1]
    assert body, t["id"]
    assert t["baselineGap"]["quote"] in body, (t["id"], "gap", t["baselineGap"]["quote"])
    for f in t["features"]:
        assert f["quote"] in body, (t["id"], f["kind"], f["quote"])
    for h in t["hardConstraints"]:
        assert h["quote"] in body, (t["id"], "hard", h["quote"])
    cq = t["designDecision"]["counterexample"]["constraintQuote"]
    assert cq in body, (t["id"], "cq", cq)
    for s in t["sourceEvidence"]:
        text = (proj / s["path"]).read_text()
        assert s["quote"] in text, (t["id"], s["path"], s["quote"][:80])

out = ROOT / "acceptance.json"
out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
print("wrote", out, "tasks", len(tasks))
