(function () {
  "use strict";

  const THEME_KEY = "novel_workshop_showcase_theme";
  const RELEASE_VERSION = "r5.66";
  const PORTABLE_SHA256 = "见 r5.66 Release 内 SHA256SUMS.txt";
  const ZIP_SHA256 = "见 r5.66 Release 内 SHA256SUMS.txt";

  /* ==================== 逐字节原样嵌入的 demo/ 文件 ==================== */
  const DEMO_BEFORE_MD = "夜色如墨，最后一班渡船缓缓驶离码头，江面被灯光镀上一层淡淡的金色。丁穗静静地站在售票窗后，微微攥紧了手里的钥匙。\n\n这是她第一次独自锁门。她知道，从今晚起，这扇窗口就是她的责任。一股说不清的暖流涌上心头，她深吸一口气，嘴角勾起一抹浅浅的笑。\n\n“都对上了吗？”老郝在电话里问。\n\n“对上了，一分不差。”丁穗轻轻地说。\n\n“那就好。”老郝顿了顿，“你比我想的要稳。”\n\n挂了电话，空气仿佛凝固了。丁穗缓缓合上账本，心头一紧，眼眶微微发热。真正的成长不是不再害怕，而是带着害怕把事情做完。这一刻，她终于明白了什么叫独当一面。\n";
  const DEMO_AFTER_MD = "末班船离了码头，窗玻璃上的灯影跟着晃了几下。丁穗把钥匙串套在手指上绕了一圈，又绕回来。\n\n锁门这件事，前三天都是老郝做的。她把铁盒里的硬币倒出来，五个一摞码在台面上，码到第二排，电话响了。\n\n“都对上了吗？”老郝在电话里问。\n\n“对上了。”丁穗说，“撕坏的那张也记了。”\n\n“那就好。”老郝说，“你比我想的要稳。”\n\n她嗯了一声，等那头先挂。账本合上的时候夹住了圆珠笔，她抽出来，插回老郝的笔筒里。卷帘门拉到一半卡住了，她踮起脚，拿肩膀顶了一下。\n";
  const DEMO_CHANGES_TXT = "改动逐句对照（原稿 → 修订稿）\n每一条只是要回头读的地方，不是结论。\n- 原稿 6 段 12 句，修订稿 6 段 10 句；一字没动的 1 句。\n- 删掉的句子（修订稿里找不到像的）：9 句\n  原稿第 1 段第 1 句：夜色如墨，最后一班渡船缓缓驶离码头，江面被灯光镀上一层淡淡的金色。\n    提示：修订稿别处还有这句里的“码头”（第 1 段）；可能挪进了别的句子，要对着读。\n  原稿第 1 段第 2 句：丁穗静静地站在售票窗后，微微攥紧了手里的钥匙。\n    提示：修订稿别处还有这句里的“丁穗”（第 1、4 段）、“钥匙”（第 1 段）；可能挪进了别的句子，要对着读。\n  原稿第 2 段第 1 句：这是她第一次独自锁门。\n    提示：修订稿别处还有这句里的“锁门”（第 2 段）；可能挪进了别的句子，要对着读。\n  原稿第 2 段第 2 句：她知道，从今晚起，这扇窗口就是她的责任。\n  原稿第 2 段第 3 句：一股说不清的暖流涌上心头，她深吸一口气，嘴角勾起一抹浅浅的笑。\n  原稿第 6 段第 1 句：挂了电话，空气仿佛凝固了。\n    提示：修订稿别处还有这句里的“电话”（第 2、3 段）；可能挪进了别的句子，要对着读。\n  原稿第 6 段第 2 句：丁穗缓缓合上账本，心头一紧，眼眶微微发热。\n    提示：修订稿别处还有这句里的“丁穗”（第 1、4 段）、“账本”（第 6 段）；可能挪进了别的句子，要对着读。\n  原稿第 6 段第 3 句：真正的成长不是不再害怕，而是带着害怕把事情做完。\n  原稿第 6 段第 4 句：这一刻，她终于明白了什么叫独当一面。\n- 新加的句子：7 句\n  修订稿第 1 段第 1 句：末班船离了码头，窗玻璃上的灯影跟着晃了几下。\n  修订稿第 1 段第 2 句：丁穗把钥匙串套在手指上绕了一圈，又绕回来。\n  修订稿第 2 段第 1 句：锁门这件事，前三天都是老郝做的。\n  修订稿第 2 段第 2 句：她把铁盒里的硬币倒出来，五个一摞码在台面上，码到第二排，电话响了。\n  修订稿第 6 段第 1 句：她嗯了一声，等那头先挂。\n  修订稿第 6 段第 2 句：账本合上的时候夹住了圆珠笔，她抽出来，插回老郝的笔筒里。\n  修订稿第 6 段第 3 句：卷帘门拉到一半卡住了，她踮起脚，拿肩膀顶了一下。\n- 改了的句子：1 句\n  原稿第 5 段第 1 句：“那就好。”老郝顿了顿，“你比我想的要稳。”\n  修订稿第 5 段第 1 句：“那就好。”老郝说，“你比我想的要稳。”\n    差在：「顿了顿」→「说」\n- 台词（“”或「」里的话）：改了 1 处，没了 0 处，新加 1 处\n  改：原稿第 4 段 “对上了，一分不差。” → 修订稿第 4 段 “对上了。”\n  新加：修订稿第 4 段 “撕坏的那张也记了。”\n- 数字和数量（带单位或量词的）：没了 1 个，新出现 3 个\n  没了“第一次”（原稿 1 处，修订稿 0 处）：原稿第 2 段第 1 句：这是她第一次独自锁门。\n  新出现“三天”（原稿 0 处，修订稿 1 处）：修订稿第 2 段第 1 句：锁门这件事，前三天都是老郝做的。\n  新出现“五个”（原稿 0 处，修订稿 1 处）：修订稿第 2 段第 2 句：她把铁盒里的硬币倒出来，五个一摞码在台面上，码到第二排，电话响了。\n  新出现“第二排”（原稿 0 处，修订稿 1 处）：修订稿第 2 段第 2 句：她把铁盒里的硬币倒出来，五个一摞码在台面上，码到第二排，电话响了。\n- 挪了位置、字没改：0 句\n- 对不上（没法一句对一句，不替你猜）：1 处\n  拿不准：像是改了这一句，也可能是删了一句、另加一句：\n    原稿第 4 段第 1 句：“对上了，一分不差。”丁穗轻轻地说。\n    修订稿第 4 段第 1 句：“对上了。”丁穗说，“撕坏的那张也记了。”\n怎么比的：段是一个非空行；句子在。！？……和换行处断开，引号里不断。两句的字（不算标点）用 difflib 比：相似度到 0.50、前后次序没乱的，算同一句改了；同一处的两句在 0.35 到 0.50 之间，放进“拿不准”；像的两句不在一处，算挪了又改；同一处的一句只是有点像、别处剩下的一句像得多（相似度高出 0.20）时，也算挪了又改，同一处那句另算删掉或新加。数字只认带单位或量词的，单独的“一”“半”只在年、天、斤这类单位前才算；千位逗号去掉再比（3,000元和3000元算同一个数），所以用逗号隔开的三位数（101，102号）会连成一个数，用顿号隔开的不会。只比字面：换了说法的会算成删一句、加一句。\n只列位置，不判对错：0 条不说明没改坏，条数多不说明改坏了；有没有作用、该不该改回，要人读。\n";

  /* ==================== 从 docs/style-cards.md 提取的全部 83 张风格卡 ==================== */
  const STYLE_CARDS_BY_LAYER = {
  "base": [
    {
      "name": "新派冷冽武侠与快意江湖风",
      "scene": "风雨客栈对饮；古道孤客夜行",
      "id": "classical-wuxia-chivalry",
      "layer": "base"
    },
    {
      "name": "硬核科幻与深空物理崇高风",
      "scene": "深空航行与天体异象；物理法则打击",
      "id": "cosmic-scifi-sublime",
      "layer": "base"
    },
    {
      "name": "重工废土与赛博机械风",
      "scene": "旧件拆解与义体土法维修；重工业废墟探索",
      "id": "cyber-wasteland-industrial",
      "layer": "base"
    },
    {
      "name": "经典赛博朋克与都会蔓生风 ※",
      "scene": "黑诊所里的尖端义体改装；黑客潜入矩阵空间",
      "id": "cyberpunk-gibson-sprawl",
      "layer": "base"
    },
    {
      "name": "西幻DND跑团与小队地下城风",
      "scene": "冒险者酒馆接取委托；地下城机关陷阱排查",
      "id": "dnd-tactical-adventure",
      "layer": "base"
    },
    {
      "name": "年代文与厂区大院家长里短风",
      "scene": "国营工厂车间与食堂打饭；供销社凭票抢购",
      "id": "era-nostalgia-compound",
      "layer": "base"
    },
    {
      "name": "暗黑奇幻与泥泞权谋风",
      "scene": "中世纪泥泞战场；王座背后的血腥背叛",
      "id": "grimdark-high-fantasy",
      "layer": "base"
    },
    {
      "name": "历史种田与铁血工业争霸风",
      "scene": "清丈田亩与钱粮算账；高炉炼钢与火器试射",
      "id": "historical-nation-building",
      "layer": "base"
    },
    {
      "name": "港风霓虹江湖与银河映像宿命风",
      "scene": "雨夜旺角窄巷追逃；茶餐厅卡座谈判",
      "id": "hk-neon-triad-noir",
      "layer": "base"
    },
    {
      "name": "无限流与规则怪谈智斗风",
      "scene": "死亡副本规则宣读；捉虫寻找规则漏洞",
      "id": "infinite-flow-rule-game",
      "layer": "base"
    },
    {
      "name": "金庸式古典厚重武侠与家国史诗风",
      "scene": "名门正派围攻或比武切磋；绝学秘籍参悟",
      "id": "jinyong-orthodox-wuxia",
      "layer": "base"
    },
    {
      "name": "乡土魔幻与黄土地野性生命力风 ※",
      "scene": "家族宗祠审判与族规；大旱饥荒、乡野情欲",
      "id": "loess-earthy-folklore",
      "layer": "base"
    },
    {
      "name": "凡人稳健流与修真算计风",
      "scene": "坊市黑市易物；杀人夺宝与毁尸灭迹",
      "id": "mortal-cultivation-pragmatic",
      "layer": "base"
    },
    {
      "name": "南洋潮湿热带与闽粤宗族暗黑风",
      "scene": "暴雨夜的百年骑楼与宗祠；热带雨林橡胶园命案",
      "id": "nanyang-tropical-gothic",
      "layer": "base"
    },
    {
      "name": "洪荒神话与先天灵宝天道风 ※",
      "scene": "不周山或紫霄宫讲道；先天灵宝出世与争夺",
      "id": "prehistoric-honghuang-dao",
      "layer": "base"
    },
    {
      "name": "民国海派苍凉与京派牧歌风",
      "scene": "十里洋场舞厅与弄堂；旧式公馆家族暗流",
      "id": "republican-mandarin-elegance",
      "layer": "base"
    },
    {
      "name": "东北冻土重工与时代凛冽悬疑风",
      "scene": "废弃国营工厂与生锈铁轨；漫长冬夜与玉米地凶案",
      "id": "rustbelt-northeast-noir",
      "layer": "base"
    },
    {
      "name": "川渝码头袍哥与茶馆麻辣江湖风",
      "scene": "老茶馆竹椅摆龙门阵；江边码头帮派立规矩",
      "id": "sichuan-teahouse-jianghu",
      "layer": "base"
    },
    {
      "name": "蒸汽朋克与维多利亚神秘学风",
      "scene": "煤气灯街巷与马车出行；神秘学仪式与炼金调配",
      "id": "steampunk-arcane-victorian",
      "layer": "base"
    },
    {
      "name": "盗墓探险与寻龙点穴堪舆风",
      "scene": "看山川走势定古墓方位；洛阳铲打探洞辨土色",
      "id": "tomb-raiding-fengshui",
      "layer": "base"
    },
    {
      "name": "魏晋风流与古典写意仙侠风",
      "scene": "修道悟法；竹林论道与抚琴",
      "id": "wei-jin-xuanxue-poetic",
      "layer": "base"
    }
  ],
  "voice": [
    {
      "name": "京味儿侃爷与王朔式解构调侃风",
      "scene": "胡同酒局吹牛抬杠；拿崇高口号开涮",
      "id": "beijing-hooligan-satire",
      "layer": "voice"
    },
    {
      "name": "博尔赫斯/特德姜式哲学科幻与迷宫风",
      "scene": "伪造古籍考证；无限循环的图书馆或迷宫",
      "id": "borgesian-meta-labyrinth",
      "layer": "voice"
    },
    {
      "name": "法式自然主义与解剖写实风",
      "scene": "社会阶层切片；虚荣与贪婪的精确描摹",
      "id": "french-naturalism-clinical",
      "layer": "voice"
    },
    {
      "name": "狂野公路与多巴胺过载咆哮风",
      "scene": "敞篷车在沙漠公路狂飙；酒精或肾上腺素过载的狂欢",
      "id": "gonzo-frenzy-roadtrip",
      "layer": "voice"
    },
    {
      "name": "暗黑童话与残酷天真寓言风",
      "scene": "森林迷路的孩童与怪屋；带有残酷代价的三个愿望",
      "id": "grimm-dark-fairytale",
      "layer": "voice"
    },
    {
      "name": "市井粗粝与废土底层求生风",
      "scene": "当铺与黑市交易；底层生计与算账",
      "id": "gritty-wasteland-survival",
      "layer": "voice"
    },
    {
      "name": "美式冷硬派侦探与黑色电影风",
      "scene": "雨夜街头追踪；私家侦探询问证人",
      "id": "hardboiled-noir-chandler",
      "layer": "voice"
    },
    {
      "name": "冰山极简与零度白描风",
      "scene": "精密操作与机械电气检修；专业人员高速配合",
      "id": "hemingway-iceberg",
      "layer": "voice"
    },
    {
      "name": "日式物哀与私小说微物风",
      "scene": "季节更替的怅惘；离别与独居日常",
      "id": "japanese-mono-no-aware",
      "layer": "voice"
    },
    {
      "name": "卡夫卡式荒诞官僚与存在主义风",
      "scene": "面对庞大荒谬的机构规则；莫名其妙的指控与审讯",
      "id": "kafkaesque-absurd-bureaucracy",
      "layer": "voice"
    },
    {
      "name": "洛式宇宙恐怖与不可名状惊悚风 ※",
      "scene": "古神遗迹探索；禁忌典籍阅读",
      "id": "lovecraftian-cosmic-horror",
      "layer": "voice"
    },
    {
      "name": "鲁迅式冷峭白话与匕首杂文风",
      "scene": "麻木看客围观；旧社会底层悲剧",
      "id": "lu-xun-ironic-dagger",
      "layer": "voice"
    },
    {
      "name": "拉美魔幻现实主义风",
      "scene": "家族兴衰宿命；神迹与日常并存",
      "id": "magical-realism-marquez",
      "layer": "voice"
    },
    {
      "name": "麦卡锡式荒野公路与旧约史诗风",
      "scene": "戈壁荒原漫长跋涉；无意义的残酷荒野遭遇战",
      "id": "mccarthy-biblical-wasteland",
      "layer": "voice"
    },
    {
      "name": "明清话本与市井世情风",
      "scene": "酒肆茶楼闲话；江湖绿林交际",
      "id": "ming-qing-vernacular",
      "layer": "voice"
    },
    {
      "name": "村上春树式都市疏离与爵士隐喻风",
      "scene": "独居做饭与家务；酒吧听黑胶唱片",
      "id": "murakami-urban-melancholy",
      "layer": "voice"
    },
    {
      "name": "俄式厚重现实与灵魂拷问风",
      "scene": "道德绝境抉择；罪恶感与救赎",
      "id": "russian-epic-realism",
      "layer": "voice"
    },
    {
      "name": "昆汀式话痨黑色幽默与暴力美学风",
      "scene": "杀手执行任务前的车内闲聊；小酒馆里的三方僵持",
      "id": "tarantino-pulp-chatter",
      "layer": "voice"
    },
    {
      "name": "维多利亚哥特与古典繁复风",
      "scene": "古老家族秘辛；教堂与古堡探索",
      "id": "victorian-gothic-ornate",
      "layer": "voice"
    },
    {
      "name": "汪曾祺/晚明小品式草木吃食风",
      "scene": "地方风物与节气小吃；小城手艺人日常",
      "id": "wang-zengqi-literati-daily",
      "layer": "voice"
    },
    {
      "name": "王尔德/奥斯汀式英伦沙龙毒舌风",
      "scene": "贵族晚宴与沙龙寒暄；体面男女的机锋互损",
      "id": "wildean-regency-satire",
      "layer": "voice"
    }
  ],
  "device": [
    {
      "name": "弹幕直播流与赛博围观互动风",
      "scene": "绝命禁地探险直播；全网围观下的高能打脸",
      "id": "bullet-screen-livestream",
      "layer": "device"
    },
    {
      "name": "孩童天真视角写成人残酷世界风",
      "scene": "战乱或灾荒中的孩童日常；不懂死亡含义的葬礼旁观",
      "id": "child-eye-innocent-cruel",
      "layer": "device"
    },
    {
      "name": "史传春秋笔法与微言大义风",
      "scene": "历史大事件收束；人物盖棺定论",
      "id": "chronicle-spring-autumn",
      "layer": "device"
    },
    {
      "name": "文言志怪与笔记小说风 ※",
      "scene": "荒村野店书生夜读；狐仙鬼魅叩门夜访",
      "id": "classical-zhiguai-liaozhai",
      "layer": "device"
    },
    {
      "name": "迪化脑补流与幕后黑手群像风",
      "scene": "主角随口敷衍被当成绝世高人指点；反派面对普通物品疯狂脑补阴谋",
      "id": "dihua-mastermind-misread",
      "layer": "device"
    },
    {
      "name": "第四天灾玩家论坛与沙盒观测风",
      "scene": "沙雕玩家集体冲锋整活；游戏官网更新公告与水帖",
      "id": "fourth-calamity-sandbox",
      "layer": "device"
    },
    {
      "name": "日式轻小说与高频吐槽风",
      "scene": "校园或异世界日常互动；奇葩队友掉链子",
      "id": "japanese-light-novel-tsukkomi",
      "layer": "device"
    },
    {
      "name": "多声部证词独白与恶女告白风 ※",
      "scene": "命案当事人各自的证词独白；礼貌表面下的恶毒自白",
      "id": "rashomon-confessional-pov",
      "layer": "device"
    },
    {
      "name": "临床收容档案与伪纪录体",
      "scene": "异常物品收容记录；临床实验观察日志",
      "id": "scp-clinical-containment",
      "layer": "device"
    },
    {
      "name": "第二人称跑团交互与催眠浸入风",
      "scene": "失忆醒来摸索环境；多重人格或内脏器官在脑内吵架",
      "id": "second-person-interactive-if",
      "layer": "device"
    },
    {
      "name": "莎士比亚式戏剧独白与古典悲剧风",
      "scene": "弑君或背叛前的午夜独白；王座坍塌时的命运诅咒",
      "id": "shakespearean-soliloquy-tragedy",
      "layer": "device"
    },
    {
      "name": "魂系碎片史诗与铭文叙事风",
      "scene": "远古遗迹与神明残骸；传奇器物背景描述",
      "id": "soulsborne-fragmented-lore",
      "layer": "device"
    },
    {
      "name": "现代主义意识流与感官折叠风",
      "scene": "恍惚与走神瞬间；创伤记忆闪回",
      "id": "stream-of-consciousness",
      "layer": "device"
    },
    {
      "name": "怪核故障与精神污染视角风",
      "scene": "精神污染与认知过载；幻觉与现实重叠",
      "id": "weirdcore-dreamcore-glitch",
      "layer": "device"
    }
  ],
  "scene": [
    {
      "name": "古言宅斗与宫闱绵里藏针风",
      "scene": "晨昏定省请安；内宅账目与中馈交接",
      "id": "ancient-boudoir-intrigue",
      "layer": "scene"
    },
    {
      "name": "极致虐恋与破碎感BE美学风",
      "scene": "决绝诀别与断情；误会解开却已天人永隔",
      "id": "angst-heartbreak-be",
      "layer": "scene"
    },
    {
      "name": "荒野求生与硬核手搓风 ※",
      "scene": "一人一狗荒岛或异星开局；清点残存物资与卡路里计算",
      "id": "bushcraft-hardcore-survival",
      "layer": "scene"
    },
    {
      "name": "章首钩子与章尾悬念风",
      "scene": "章节开头的第一段；章节结尾的最后一段",
      "id": "chapter-hook-cliffhanger",
      "layer": "scene"
    },
    {
      "name": "追逐逃亡与潜入渗透风",
      "scene": "街巷屋顶追逐；被追杀时的逃亡",
      "id": "chase-and-infiltration",
      "layer": "scene"
    },
    {
      "name": "庙堂权谋与世家暗流风",
      "scene": "朝堂奏对与问责；世家宴席机锋",
      "id": "court-intrigue-undercurrent",
      "layer": "scene"
    },
    {
      "name": "硬核行业剧与律政医疗商战风",
      "scene": "无影灯下危重抢救；法庭交叉质证交锋",
      "id": "elite-procedural-workplace",
      "layer": "scene"
    },
    {
      "name": "多人群戏调度风",
      "scene": "五人以上的会议或宴席；团队行动前的战术部署",
      "id": "ensemble-dialogue-staging",
      "layer": "scene"
    },
    {
      "name": "宏观绞肉战场与多线蒙太奇风",
      "scene": "防线攻防与兽潮冲击；小队战术协同推进",
      "id": "epic-warfare-panoramic",
      "layer": "scene"
    },
    {
      "name": "设定信息渗透与投放风",
      "scene": "新地点或新势力首次登场；规则与世界观需要交代",
      "id": "exposition-drip-feed",
      "layer": "scene"
    },
    {
      "name": "中式民俗诡谲与红白怪谈风",
      "scene": "荒村古宅探索；民俗祭祀与红白喜事",
      "id": "folk-eerie-horror",
      "layer": "scene"
    },
    {
      "name": "舌尖美食与百工造物极致感官风",
      "scene": "厨师颠勺与刀工特写；铁匠锻刀与淬火",
      "id": "gastronomic-artisanal-craft",
      "layer": "scene"
    },
    {
      "name": "黄金时代暴风雪山庄与本格推理风",
      "scene": "孤岛庄园晚宴命案；全员集合指认凶手",
      "id": "golden-age-whodunit-puzzle",
      "layer": "scene"
    },
    {
      "name": "冷硬机锋与极限博弈风",
      "scene": "柜台前后的利益盘剥与试探；敌我身份未明的压迫性对话",
      "id": "hardboiled-confrontation",
      "layer": "scene"
    },
    {
      "name": "高帧率冷兵器解剖搏杀风",
      "scene": "拔剑对峙与突发偷袭；预判闪避与慢动作特写",
      "id": "high-kinetic-combat",
      "layer": "scene"
    },
    {
      "name": "高张力成年推拉与极限暧昧风",
      "scene": "狭窄空间近距离对峙；替对方包扎或整理衣领",
      "id": "high-tension-adult-romance",
      "layer": "scene"
    },
    {
      "name": "大女主无CP杀伐搞事业爽风",
      "scene": "夺权登基或执掌大权；手撕背叛者与清理门户",
      "id": "infinite-matriarch-cool",
      "layer": "scene"
    },
    {
      "name": "反套路沙雕与冷面黑色幽默风",
      "scene": "绝境中的冷面自嘲；穷困潦倒时的荒诞算账",
      "id": "meta-anti-cliche-comedy",
      "layer": "scene"
    },
    {
      "name": "硬汉刑侦与现场推演风",
      "scene": "案发现场物证勘查；从痕迹逆推作案过程",
      "id": "noir-detective-deduction",
      "layer": "scene"
    },
    {
      "name": "少年漫竞技分镜与零点一秒赛场燃风",
      "scene": "终场前读秒绝杀；体力透支的极限拉锯",
      "id": "shonen-sports-adrenaline",
      "layer": "scene"
    },
    {
      "name": "市井温情与日常烟火风",
      "scene": "生死战后的喘息休整；清晨街巷早点铺",
      "id": "slice-of-life-warmth",
      "layer": "scene"
    },
    {
      "name": "甜宠治愈与暖系日常烟火风",
      "scene": "雨天共撑一伞；厨房做饭与投喂",
      "id": "sweet-healing-fluff",
      "layer": "scene"
    },
    {
      "name": "军事科技惊悚与战术CQB风",
      "scene": "特种小队室内突入；指挥中心多线调度",
      "id": "techno-thriller-clancy",
      "layer": "scene"
    },
    {
      "name": "幽闭悬疑试探风",
      "scene": "死物异动与诡异声响；敌我不明的暗号试探",
      "id": "tense-suspense-probe",
      "layer": "scene"
    },
    {
      "name": "场景过渡与时间压缩风",
      "scene": "两场重头戏之间的衔接；数日到数年的时间跳跃",
      "id": "transition-time-compression",
      "layer": "scene"
    },
    {
      "name": "都市阶层反差与快节奏爽文风",
      "scene": "高端酒会或拍卖会；势利眼刁难与身份揭晓",
      "id": "urban-power-slap",
      "layer": "scene"
    },
    {
      "name": "热血玄幻与高燃破境流",
      "scene": "绝境强行破境；越级强势镇压",
      "id": "xuanhuan-hotblooded-upgrade",
      "layer": "scene"
    }
  ]
};

  const CARD_BY_ID = {};
  Object.keys(STYLE_CARDS_BY_LAYER).forEach((layerKey) => {
    STYLE_CARDS_BY_LAYER[layerKey].forEach((card) => {
      CARD_BY_ID[card.id] = card;
    });
  });

  /* ==================== Tab 1: 三阶段与单章五步流程数据 ==================== */
  const WORKFLOW_PHASES = [
    {
      id: "opening",
      num: "①",
      title: "开书三步 · 定方向与首卷纲",
      badge: "开书阶段",
      desc: "先查目标平台同类榜单与样章，作者定方向后再排全书大纲与首卷卷纲。",
      steps: [
        {
          id: "open-rank",
          label: "1.1 查同类榜单",
          role: "群外按需 · 执行主编",
          roleType: "群外按需",
          input: "目标平台、读者定位与细分类型；缺数据时须明确写出缺口。",
          output: "标明榜名、采样日期、作品链接与榜单指标的可选方向和依据。",
          boundary: "只提供事实样本与可选方向，不替作者拍板开什么题材；作者选定方向前不直接铺开正文。",
          extraLabel: "开书协作策略交接模板（可直接写入本书作品档案）",
          extraCode:
            "本书《____》采用长篇团队五步流程。先由执行主编查目标平台的同类榜单，交对标样本和可选方向，由我定方向后再排全书大纲与首卷卷纲。群内只在我点名时回复。初稿用本章章纲和事实摘要直接写。场景、对白分两次在群外处理。核实岗只交问题单，我确认的最终正文交事实账登记。"
        },
        {
          id: "open-sample",
          label: "1.2 拆同类样章",
          role: "群外按需 · 技法与审改案例库",
          roleType: "群外按需",
          input: "几部有代表性的同类开篇样本与作者明确想看的问题。",
          output: "用开篇原文定位读者何时看到主角目标、第一次冲突和第一次兑现；只提炼可观察手法。",
          boundary: "不搬原作人物、台词和桥段；拆文落成候选技法卡后须经试写与作者采纳才可在本书正式启用。"
        },
        {
          id: "open-outline",
          label: "1.3 全书大纲与首卷卷纲",
          role: "作者拍板 ＋ 章纲编剧 ＋ 项目档案与事实账",
          roleType: "作者主控",
          input: "作者选定的开书方向、核心设定与角色初始关系。",
          output: "全书大纲（长期目标、主要转折、结局方向）、首卷卷纲（本卷承诺与推进顺序）以及初始事实账（分开记人物、器物与知情状态）。",
          boundary: "已有大纲的书可从当前卷、当前章直接接入；同一章只选一套交接顺序，避免流程串线。"
        }
      ]
    },
    {
      id: "chapter",
      num: "②",
      title: "单章五步 · V1–V4 与作者定稿入账",
      badge: "核心循环",
      desc: "一章单向交接：V1 初稿、V2 补现场、V3 磨对白节奏、3.5 本地脚本检查、V4 只读核实单，最后作者定稿入事实账。",
      steps: [
        {
          id: "ch-v1",
          label: "① V1 主笔初稿",
          role: "群内常驻 · 正文主笔",
          roleType: "群内常驻",
          input: "本章章纲 ＋ 当前事实摘要（细纲至少写明目标情绪、主角选择与本章压住不揭的信息）。",
          output: "V1 初稿：写清人物为什么动手或开口、受什么阻碍、最后局面怎样变化，只交完整正文。",
          boundary: "主笔交出 V1 即止；在后续群外补现场与磨对白期间，群内主笔与审校两岗保持静默，不提前插手。"
        },
        {
          id: "ch-v2",
          label: "② V2 补现场",
          role: "群外编辑席 · 场景编辑",
          roleType: "群外编辑席",
          input: "V1 初稿 ＋ 本场可用的参考图、平面草图或文字资料（无图则沿用原文既有空间）。",
          output: "V2 场景稿：让读者看清站位、视线、声源与器物如何移动。",
          boundary: "必须保住行动结果、人物掌握的线索与时间顺序；遇到动作疑点只引用原句答疑，作者要求修改时再交局部改稿。"
        },
        {
          id: "ch-v3",
          label: "③ V3 磨对白与节奏",
          role: "群外编辑席 · 对白与叙事编辑",
          roleType: "群外编辑席",
          input: "V2 场景稿 ＋ 一小段参考文本 ＋ 一个可观察的学习重点（例如「熟人听到半句话就接得上」）。",
          output: "V3 范本稿：优化接话、停顿、段落衔接与细节披露顺序。",
          boundary: "保住事件先后、承诺、证据与人物策略；参考范本中的特有称呼与标志性意象必须留在范本里，不带进正文。"
        },
        {
          id: "ch-check",
          label: "③.5 本地交接检查",
          role: "可选只读脚本 · check_chapter_handoff.py",
          roleType: "本地脚本",
          input: "待送审的 V3 范本稿（Python 3.9+，只读本地文件、不调用模型）。",
          output: "三态退出码：0 passed（可交 V4）、1 review_required（回看重复段/疑似占位/惯用句并记录取舍）、2 blocked（解码失败、空字节、空稿或合并冲突标记，须先恢复文件）。",
          boundary: "纯聊天无脚本环境可按同样规则人工核读并记为「未运行」；本地检查只做结构防呆，不替代剧情与文笔判断。",
          extraLabel: "本地交接检查命令（在完整包解压目录运行）",
          extraCode: "python3 skills/novel-workshop/scripts/check_chapter_handoff.py 第001章_V3范本.md"
        },
        {
          id: "ch-v4",
          label: "④ V4 群内只读审校",
          role: "群内常驻 · 连续性审校",
          roleType: "群内常驻",
          input: "一次交齐本章章纲、事实摘要、V1、V2、V3，以及本轮本地检查结果（若有）。",
          output: "V4 核实单：逐条列出漏戏/偏航、角色知情越界、动作与物件状态冲突，每条写清「V3 原句／对照来源及原句／冲突是什么」。",
          boundary: "只读正文、停在问题单，绝不自动触发主笔返工。典型交接例：章纲约定「信封始终未拆」，V2 写塞回抽屉、V3 改成了「读完信再塞回抽屉」——核实单标出读信提前，交由作者裁定保哪项事实。"
        },
        {
          id: "ch-final",
          label: "⑤ 作者定稿与事实账",
          role: "作者 ＋ 项目事实账",
          roleType: "作者主控",
          input: "V1 初稿、V2 场景稿、V3 范本稿与 V4 核实单。",
          output: "本章定稿 ＋ 事实变化登记（定稿章段、发生时点、客观事实、读者得知位置、各角色获知渠道）＋ 下章相关摘要。",
          boundary: "作者选最愿意接着读的一版为底，可局部换回前版并复读拼接处；只有作者明确采纳后，事实账才据最终正文入账。下一章开写只需交章纲与最新事实摘要。"
        }
      ]
    },
    {
      id: "closing",
      num: "③",
      title: "卷末与完本交付",
      badge: "收束核验",
      desc: "卷末逐项追查承诺与伏笔，回改旧章时追溯受影响后章，完本由作者确认取舍后整序出件。",
      steps: [
        {
          id: "close-volume",
          label: "3.1 卷末跨章终审",
          role: "群外按需 · 跨章终审 ＋ 作者裁定",
          roleType: "群外按需",
          input: "本卷全部定稿正文、卷纲承诺清单与前卷遗留项。",
          output: "逐项标明「已兑现／有意延后／需处理」并附对应章段的核对表。",
          boundary: "核对官只列证据与缺口，不擅自替作者填坑或删改旧章；若决定回改旧章，必须沿旧事实引用重核所有受影响后章后再更新账本。"
        },
        {
          id: "close-next",
          label: "3.2 延后项转入下一卷",
          role: "章纲编剧 ＋ 项目档案与事实账",
          roleType: "群外按需",
          input: "作者确认「有意延后」的伏笔清单与最新卷末事实状态。",
          output: "下一卷卷纲与压缩后的下一卷开篇事实摘要（退场人物仍保留在完整档案中可随时回查）。",
          boundary: "事实只进本书指定的权威记录（新建 JSON 项目可用 _tracking-state.json，已有项目沿用原文件及 data.facts）。"
        },
        {
          id: "close-deliver",
          label: "3.3 完本确认与版本交付",
          role: "跨章终审 ＋ 作者 ＋ 校对与版本交付",
          roleType: "作者主控",
          input: "全书主线与结局核对单、作者有意保留的开放项清单。",
          output: "按卷章排序的全书定稿目录、文件名核对记录与必要的版本说明。",
          boundary: "版本交付岗严格按作者已确认的正文出件，不在最终交付环节擅自润色或改动内容。"
        }
      ]
    }
  ];

  /* ==================== Tab 2: 改稿对照亮点与结构化解析 ==================== */
  const DIFF_PARAGRAPH_TAGS = [
    ["deai"],
    ["deai", "facts"],
    ["dialogue"],
    ["dialogue"],
    ["dialogue"],
    ["deai"]
  ];

  const DIFF_FOCUS_OPTIONS = [
    {
      id: "all",
      label: "全部",
      insight:
        "完整对照：原稿 6 段 12 句（213 汉字）→ 修订稿 6 段 10 句（177 汉字，少 36 字 / -17%）；一字未动仅第 3 段 1 句。点击上方其他筛选芯片，可聚焦查看去 AI 味动作补全、对白信息差与数字核对三类变化。"
    },
    {
      id: "deai",
      label: "去 AI 味与动作补全",
      insight:
        "聚焦第 1、2、6 段：prose_lint.py --hint deai 在原稿标出 19 处要复核的位置（含「深吸一口气」「嘴角勾起一抹」「心头一紧」「眼眶微微发热」4 处现成身体反应及「真正的成长不是……而是……」点题句）。修订稿把抽象抒情换成具体物件动作——绕钥匙串、硬币五个一摞码台面、账本夹圆珠笔、踮脚拿肩膀顶卡住的卷帘门，字面规则命中归零（仅代表规则未命中，不代替人读判断）。"
    },
    {
      id: "dialogue",
      label: "对白与信息差",
      insight:
        "聚焦第 3、4、5 段：第 3 段老郝问话原样保留；第 4 段原稿「对上了，一分不差。」改为「对上了。」并新加一句「撕坏的那张也记了。」（既压掉套话，又多给读者一条关于坏票入账的细节线索，changes.txt 把这句归入「拿不准」请作者对着读）；第 5 段把动作修饰「顿了顿」简化为中性说话人标记「说」。"
    },
    {
      id: "facts",
      label: "事实与数字核对",
      insight:
        "聚焦第 2 段：detail_check.py changes 专门抽出带单位/量词的数量变化——原稿的「第一次」没了，修订稿新引入了「三天」（前三天都是老郝做的）、「五个」（五个一摞）与「第二排」。脚本提醒作者回头核查：前文有没有写过她刚上岗三天？硬币数量和台面细节会不会与前后章冲突？"
    }
  ];

  function parseChangesReport(rawText) {
    const lines = rawText.replace(/\r\n/g, "\n").split("\n");
    const sections = [];
    let current = null;
    const footerNotes = [];

    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i];
      if (!line.trim()) continue;
      if (line.startsWith("改动逐句对照") || line.startsWith("每一条只是")) {
        continue;
      }
      if (line.startsWith("怎么比的：") || line.startsWith("只列位置，不判对错：")) {
        footerNotes.push(line);
        continue;
      }
      if (line.startsWith("- ")) {
        const heading = line.slice(2);
        let category = "all";
        let badge = "摘要";
        if (heading.startsWith("删掉的句子")) {
          category = "deai";
          badge = "去 AI 味与动作补全";
        } else if (heading.startsWith("新加的句子")) {
          category = "deai";
          badge = "去 AI 味与动作补全";
        } else if (heading.startsWith("改了的句子") || heading.startsWith("台词") || heading.startsWith("对不上")) {
          category = "dialogue";
          badge = "对白与信息差";
        } else if (heading.startsWith("数字和数量")) {
          category = "facts";
          badge = "事实与数字核对";
        }
        current = { heading, category, badge, entries: [] };
        sections.push(current);
      } else if (current) {
        if (line.startsWith("    ") && current.entries.length > 0) {
          current.entries[current.entries.length - 1].hints.push(line.trim());
        } else {
          current.entries.push({ text: line.trim(), hints: [] });
        }
      }
    }
    return { sections, footerNotes };
  }

  const PARSED_CHANGES = parseChangesReport(DEMO_CHANGES_TXT);

  /* ==================== Tab 3: 四层风格卡与 5 组经典组合 ==================== */
  const STYLE_LAYERS = [
    {
      key: "base",
      num: "1",
      name: "世界观底色",
      en: "base",
      count: 21,
      cap: "每场最多 1 张",
      role: "定世界呈现的质感、年代器物与取材方向（如重工废土、武侠、蒸汽朋克、年代厂区）。",
      r560Rule:
        "r5.60 起：本书已有你的原文样本或写定文风卡时，base 层默认不挑；无样本时可在项目配置填可选的 fixed_base_card（仅限你明确指定全书底色时填）。"
    },
    {
      key: "voice",
      num: "2",
      name: "整体文风",
      en: "voice",
      count: 21,
      cap: "每场最多 1 张",
      role: "管叙述怎样说话、离人物多近、怎样留白（如冰山极简、市井粗粝、冷硬侦探、日常风物）。",
      r560Rule:
        "r5.60 起：有作者原文样本或本书文风卡时默认不挑；卡里分句长短与语气词只说叙述，台词仍照说话人和当下处境走。"
    },
    {
      key: "device",
      num: "3",
      name: "视角与文体装置",
      en: "device",
      count: 14,
      cap: "每场最多 1 张",
      role: "管读者通过什么形式看见事件（如孩童视角、临床档案体、多声部独白、第二人称交互）。",
      r560Rule:
        "r5.60 起：写死人称、文白或排版的 10 张卡（其中 8 张在 device 层，2 张在 voice 层）不靠自动识别加载，仅作者点名或本场本身是档案/弹幕/帖子时启用。"
    },
    {
      key: "scene",
      num: "4",
      name: "场景功能",
      en: "scene",
      count: 27,
      cap: "每场最多 2 张（挂技法卡时最多 1）",
      role: "管眼前这一场戏怎样推进与组织（谈判博弈、追逐潜入、多人群戏、日常歇脚、场景过渡等）。",
      r560Rule:
        "r5.60 起：仅 12 张 functional-modes 不挑题材，其余 15 张须先过本书题材关；换场重新识别，打斗卡不带入战后休整场。"
    }
  ];

  const CLASSIC_COMBOS = [
    {
      id: "wasteland-negotiation",
      title: "废土黑市谈判",
      cards: ["cyber-wasteland-industrial", "gritty-wasteland-survival", "hardboiled-confrontation"],
      layers: "base + voice + scene",
      focus: "工业质感、底层算账的口吻、利益与底牌的试探"
    },
    {
      id: "enclosed-suspense",
      title: "封闭空间悬疑",
      cards: ["hemingway-iceberg", "tense-suspense-probe"],
      layers: "voice + scene",
      focus: "克制表达与不确定信息形成压力，人物知情范围照前文"
    },
    {
      id: "small-town-daily",
      title: "小城日常与歇脚",
      cards: ["wang-zengqi-literati-daily", "slice-of-life-warmth"],
      layers: "voice + scene",
      focus: "风物、手艺和日常关系；不为了场面变化强添冲突"
    },
    {
      id: "archive-investigation",
      title: "档案形式的异常调查",
      cards: ["scp-clinical-containment", "tense-suspense-probe"],
      layers: "device + scene",
      focus: "用观察记录和信息缺口组织悬疑；仅在你选了档案体时使用"
    },
    {
      id: "wuxia-combat",
      title: "江湖近身交锋",
      cards: ["classical-wuxia-chivalry", "high-kinetic-combat"],
      layers: "base + scene",
      focus: "江湖规矩、身体距离与动作后果；能力边界和伤势照设定"
    }
  ];

  const MUTUAL_EXCLUSIONS = [
    ["gritty-wasteland-survival", "hemingway-iceberg", "卡库既定互斥（粗粝底层求生与冰山极简不同用）"],
    ["wei-jin-xuanxue-poetic", "high-kinetic-combat", "r5.60 新增互斥（魏晋写意仙侠与高帧率解剖搏杀不同用）"]
  ];

  const REQUEST_MODES = [
    { id: "dialogue", label: "对白与节奏修改" },
    { id: "scene-deai", label: "补现场与去 AI 味" },
    { id: "draft-cards", label: "按风格卡起草新段" },
    { id: "outline", label: "开书大纲与卷纲" }
  ];

  /* ==================== Tab 4: 分平台命令数据 ==================== */
  const OS_CONFIGS = [
    {
      id: "windows",
      label: "Windows",
      installCmd:
        "# 在完整包解压目录运行（需要 Python 3.9+）\n" +
        "# 1) 安装到 Codex 默认技能目录\n" +
        "python install.py\n\n" +
        "# 2) 安装到 Claude Code 技能目录\n" +
        "python install.py --dest \"~/.claude/skills\"\n\n" +
        "# 3) 已有旧版升级前先预览带走哪些项目文件\n" +
        "python install.py --upgrade --dry-run",
      workbenchCmd:
        "# 方式 A（免记命令）：进入技能目录 scripts/oh-story/ 双击\n" +
        "#   open-workbench.cmd       -> 只读浏览（默认推荐）\n" +
        "#   open-workbench-edit.cmd  -> 允许改稿（进页面后再点“开始编辑”）\n" +
        "#   open-workbench-demo.cmd  -> 在临时目录试用合成示例\n\n" +
        "# 方式 B（命令行，需要 Node.js 18+）\n" +
        "node scripts/oh-story/dashboard-server.mjs --root \"D:/小说/我的作品\" --open\n" +
        "# 如需开启编辑开关：\n" +
        "node scripts/oh-story/dashboard-server.mjs --root \"D:/小说/我的作品\" --open --allow-edit",
      handoffCmd:
        "# 单章 V3 交 V4 审校前的本地只读检查\n" +
        "# 在完整包解压目录运行，稿件换成你自己的路径\n" +
        "python skills/novel-workshop/scripts/check_chapter_handoff.py 第001章_V3范本.md\n\n" +
        "# 校验完整包 SHA-256（文件名改成你下载的那一份）\n" +
        "certutil -hashfile novel-workshop-commercial-r5.66.zip SHA256",
      notes:
        "Windows 提示：r5.61 起 project_state.py、learning_loop.py 通过 _platform_io.py、workflow_guard.py 自带 msvcrt 分支，写了原生 Windows 的加锁；CI 在 GitHub 托管的 windows-latest 运行器上跑测试，Windows 桌面真机未验证。工作台与 install.py 在 Windows 上的实机边界见下方限制表。"
    },
    {
      id: "macos",
      label: "macOS",
      installCmd:
        "# 在完整包解压目录运行（需要 Python 3.9+）\n" +
        "# 1) 安装到 Codex 默认技能目录\n" +
        "python3 install.py\n\n" +
        "# 2) 安装到 Claude Code 技能目录\n" +
        "python3 install.py --dest \"~/.claude/skills\"\n\n" +
        "# 3) 升级预览\n" +
        "python3 install.py --upgrade --dry-run",
      workbenchCmd:
        "# 从 ZIP 解压出的 .command 默认无执行权限，建议终端运行：\n" +
        "cd scripts/oh-story\n" +
        "sh open-workbench.command        # 只读\n" +
        "sh open-workbench-edit.command   # 可改稿\n" +
        "# 若希望双击启动，先赋权一次：chmod +x *.command\n\n" +
        "# 或直接运行服务（需要 Node.js 18+）：\n" +
        "node scripts/oh-story/dashboard-server.mjs --root \"$HOME/Documents/我的作品\" --open",
      handoffCmd:
        "# 单章 V3 交 V4 审校前的本地只读检查\n" +
        "# 在完整包解压目录运行，稿件换成你自己的路径\n" +
        "python3 skills/novel-workshop/scripts/check_chapter_handoff.py 第001章_V3范本.md\n\n" +
        "# 校验完整包 SHA-256（文件名改成你下载的那一份）\n" +
        "shasum -a 256 novel-workshop-commercial-r5.66.zip",
      notes:
        "macOS 提示：可改稿模式下按 ⌘S 保存，未保存修改会先存浏览器本地草稿，每次保存前会在作品根目录自动做备份。注意：r5.65 起 CI 配了 GitHub 托管的 macos-latest 运行器，写这一句时（2026-12-06）它还没有跑过，未验证；托管运行器不是 macOS 实机，脚本、工作台与 install.py 都没有在 macOS 实机与不分大小写文件系统上跑过，未验证。install.py 不装进路径上带链接的目录，macOS 的 /tmp、/var 是链接，装到那里会被拒绝（照代码读的，未验证）。（r5.66 补，2026-12-23：r5.65 的提交 2026-12-06 在 GitHub 托管的 Linux、Windows、macOS 三种运行器上都跑完了，结果通过；macOS 实机照旧未验证。）"
    },
    {
      id: "linux",
      label: "Linux",
      installCmd:
        "# 在完整包解压目录运行（需要 Python 3.9+）\n" +
        "# 1) 安装到 Codex 默认技能目录\n" +
        "python3 install.py\n\n" +
        "# 2) 安装到 Claude Code 技能目录\n" +
        "python3 install.py --dest \"~/.claude/skills\"\n\n" +
        "# 3) 升级预览\n" +
        "python3 install.py --upgrade --dry-run",
      workbenchCmd:
        "# 终端启动（进入技能目录的 scripts/oh-story/）\n" +
        "sh open-workbench.command        # 只读\n" +
        "sh open-workbench-edit.command   # 可改稿\n\n" +
        "# 或直接运行服务（需要 Node.js 18+，默认端口 43110）\n" +
        "node scripts/oh-story/dashboard-server.mjs --root \"$HOME/novels/my-book\" --open",
      handoffCmd:
        "# 单章 V3 交 V4 审校前的本地只读检查\n" +
        "# 在完整包解压目录运行，稿件换成你自己的路径\n" +
        "python3 skills/novel-workshop/scripts/check_chapter_handoff.py 第001章_V3范本.md\n\n" +
        "# 校验完整包 SHA-256（文件名改成你下载的那一份）\n" +
        "sha256sum novel-workshop-commercial-r5.66.zip",
      notes:
        "Linux 提示：整套回归测试（r5.62 起放回仓库 tests/）在 Linux 上跑过；CI 在 GitHub 托管的 ubuntu-latest 运行器上跑。POSIX 文件锁脚本（project_state.py、learning_loop.py、chapter_gate.py status）在 Linux 上可正常运行。"
    }
  ];

  /* ==================== 应用状态 ==================== */
  let activeTab = "overview";
  let activePhaseId = "chapter";
  let activeStepId = "ch-v1";
  let activeDiffView = "side-by-side";
  let activeDiffFocus = "all";
  let activeLayerKey = "base";
  let activeComboId = "";
  let activeReqMode = "dialogue";
  let activeOsId = "windows";
  let toastTimer = null;

  /* ==================== 通用工具函数 ==================== */
  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function prefersReducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
  }

  function fallbackCopy(text, successMsg) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      showToast(successMsg || "已复制到剪贴板");
    } catch (_err) {
      showToast("复制失败，请手动选中复制");
    }
    document.body.removeChild(ta);
  }

  function copyText(text, successMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => showToast(successMsg || "已复制到剪贴板"),
        () => fallbackCopy(text, successMsg)
      );
    } else {
      fallbackCopy(text, successMsg);
    }
  }

  /* ==================== 主题切换 ==================== */
  function applyTheme(theme) {
    const root = document.documentElement;
    const btn = document.getElementById("themeToggle");
    if (theme === "dark") {
      root.setAttribute("data-theme", "dark");
      if (btn) btn.textContent = "暖纸模式";
    } else {
      root.removeAttribute("data-theme");
      if (btn) btn.textContent = "深色模式";
    }
  }

  function initTheme() {
    let saved = null;
    try {
      saved = localStorage.getItem(THEME_KEY);
    } catch (_err) {}
    if (!saved && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      saved = "dark";
    }
    applyTheme(saved === "dark" ? "dark" : "light");
    const btn = document.getElementById("themeToggle");
    if (btn) {
      btn.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        applyTheme(next);
        try {
          localStorage.setItem(THEME_KEY, next);
        } catch (_err) {}
      });
    }
  }

  /* ==================== 标签页切换与键盘支持 ==================== */
  function switchTab(tabId) {
    activeTab = tabId;
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      const isMatch = btn.dataset.tab === tabId;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-selected", String(isMatch));
    });
    document.querySelectorAll(".panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === "panel-" + tabId);
    });
    window.scrollTo({ top: 0, behavior: prefersReducedMotion() ? "auto" : "smooth" });
  }

  function initTabKeyboardNav() {
    const tabs = Array.from(document.querySelectorAll('.tabbar [role="tab"]'));
    tabs.forEach((tab, idx) => {
      tab.addEventListener("keydown", (event) => {
        let targetIdx = null;
        if (event.key === "ArrowRight") targetIdx = (idx + 1) % tabs.length;
        else if (event.key === "ArrowLeft") targetIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (event.key === "Home") targetIdx = 0;
        else if (event.key === "End") targetIdx = tabs.length - 1;
        if (targetIdx !== null) {
          event.preventDefault();
          const nextTab = tabs[targetIdx];
          switchTab(nextTab.dataset.tab);
          nextTab.focus();
        }
      });
    });
  }

  /* ==================== Tab 1: 三阶段与单章五步渲染 ==================== */
  function renderWorkflowExplorer() {
    const phaseCardsEl = document.getElementById("phaseCards");
    const stepChipsEl = document.getElementById("phaseStepChips");
    const detailEl = document.getElementById("phaseDetail");
    if (!phaseCardsEl || !stepChipsEl || !detailEl) return;

    const currentPhase = WORKFLOW_PHASES.find((p) => p.id === activePhaseId) || WORKFLOW_PHASES[1];
    if (!currentPhase.steps.some((s) => s.id === activeStepId)) {
      activeStepId = currentPhase.steps[0].id;
    }
    const currentStep = currentPhase.steps.find((s) => s.id === activeStepId) || currentPhase.steps[0];

    phaseCardsEl.innerHTML = WORKFLOW_PHASES.map((phase) => {
      const active = phase.id === currentPhase.id;
      return `
        <button type="button" class="layer-card ${active ? "active" : ""}" data-phase="${phase.id}" aria-pressed="${active}">
          <div class="layer-card-head">
            <span style="display:inline-flex; align-items:center; gap:8px;">
              <span class="layer-num">${escapeHtml(phase.num)}</span>
              <span class="layer-title">${escapeHtml(phase.title)}</span>
            </span>
            <span class="badge ${active ? "badge-accent" : ""}">${escapeHtml(phase.badge)}</span>
          </div>
          <p class="layer-desc">${escapeHtml(phase.desc)}</p>
        </button>
      `;
    }).join("");

    stepChipsEl.innerHTML = currentPhase.steps.map((step) => {
      const active = step.id === currentStep.id;
      return `<button type="button" class="chip ${active ? "active" : ""}" data-step="${step.id}" aria-pressed="${active}">${escapeHtml(step.label)}</button>`;
    }).join("");

    const roleBadgeClass =
      currentStep.roleType === "群内常驻"
        ? "badge-accent"
        : currentStep.roleType === "群外编辑席" || currentStep.roleType === "本地脚本"
          ? "badge-slate"
          : "badge-ok";

    const extraBlock = currentStep.extraCode
      ? `
        <div class="code-wrap" style="margin-top:14px;">
          <div class="code-toolbar">
            <strong>${escapeHtml(currentStep.extraLabel)}</strong>
            <button type="button" class="btn btn-sm" data-copy-extra="1">复制</button>
          </div>
          <pre class="code-block prose-pre">${escapeHtml(currentStep.extraCode)}</pre>
        </div>
      `
      : "";

    detailEl.innerHTML = `
      <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap;">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <strong style="font-size:16.5px; color:var(--ink-strong);">${escapeHtml(currentStep.label)}</strong>
          <span class="badge ${roleBadgeClass}">${escapeHtml(currentStep.role)}</span>
        </div>
        <span class="field-hint" style="margin:0;">${escapeHtml(currentPhase.title)}</span>
      </div>
      <div class="detail-grid">
        <div class="detail-cell">
          <div class="detail-cell-label">交入材料（给什么）</div>
          <p>${escapeHtml(currentStep.input)}</p>
        </div>
        <div class="detail-cell">
          <div class="detail-cell-label">本步产出（拿回什么）</div>
          <p>${escapeHtml(currentStep.output)}</p>
        </div>
        <div class="detail-cell">
          <div class="detail-cell-label">职责边界与交接纪律</div>
          <p>${escapeHtml(currentStep.boundary)}</p>
        </div>
      </div>
      ${extraBlock}
    `;

    phaseCardsEl.querySelectorAll("[data-phase]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activePhaseId = btn.dataset.phase;
        const nextPhase = WORKFLOW_PHASES.find((p) => p.id === activePhaseId);
        activeStepId = nextPhase ? nextPhase.steps[0].id : "";
        renderWorkflowExplorer();
      });
    });

    stepChipsEl.querySelectorAll("[data-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeStepId = btn.dataset.step;
        renderWorkflowExplorer();
      });
    });

    const extraCopyBtn = detailEl.querySelector("[data-copy-extra]");
    if (extraCopyBtn && currentStep.extraCode) {
      extraCopyBtn.addEventListener("click", () => copyText(currentStep.extraCode, "已复制该步模板 / 命令"));
    }
  }

  /* ==================== Tab 2: 真实改稿对照渲染 ==================== */
  function splitParagraphsExact(rawText) {
    return rawText.replace(/\r\n/g, "\n").trimEnd().split("\n\n");
  }

  function renderDiffSection() {
    const viewChipsEl = document.getElementById("diffViewChips");
    const focusChipsEl = document.getElementById("diffFocusChips");
    const metricsEl = document.getElementById("diffMetrics");
    const sideWrap = document.getElementById("diffSideBySideWrap");
    const changesWrap = document.getElementById("diffChangesWrap");
    const beforeList = document.getElementById("diffBeforeList");
    const afterList = document.getElementById("diffAfterList");
    const insightBox = document.getElementById("diffInsightBox");
    const structuredEl = document.getElementById("diffChangesStructured");
    const rawChangesEl = document.getElementById("rawChangesOutput");

    if (!viewChipsEl || !focusChipsEl || !metricsEl || !sideWrap || !changesWrap || !beforeList || !afterList || !insightBox || !structuredEl || !rawChangesEl) {
      return;
    }

    const views = [
      { id: "side-by-side", label: "并排原文对照" },
      { id: "changes", label: "逐句变更与原因拆解 (changes.txt)" }
    ];

    viewChipsEl.innerHTML = views.map((v) => {
      const active = v.id === activeDiffView;
      return `<button type="button" class="chip ${active ? "active" : ""}" data-diff-view="${v.id}" aria-pressed="${active}">${escapeHtml(v.label)}</button>`;
    }).join("");

    focusChipsEl.innerHTML = DIFF_FOCUS_OPTIONS.map((f) => {
      const active = f.id === activeDiffFocus;
      return `<button type="button" class="chip ${active ? "active" : ""}" data-diff-focus="${f.id}" aria-pressed="${active}">${escapeHtml(f.label)}</button>`;
    }).join("");

    metricsEl.innerHTML = `
      <div class="stat-box">
        <div class="stat-val">213 → 177 字</div>
        <div class="stat-label">汉字净减 36 字（-17%）</div>
      </div>
      <div class="stat-box">
        <div class="stat-val">19 → 0 处</div>
        <div class="stat-label"><code>prose_lint --hint deai</code> 提示</div>
      </div>
      <div class="stat-box">
        <div class="stat-val">删 9 · 加 7 · 改 1</div>
        <div class="stat-label">一字未动 1 句 · 拿不准 1 处</div>
      </div>
      <div class="stat-box">
        <div class="stat-val">台词 +1 · 数字 +3</div>
        <div class="stat-label">没了 1 个旧量词，新增 3 处具体量词</div>
      </div>
    `;

    sideWrap.classList.toggle("hidden", activeDiffView !== "side-by-side");
    changesWrap.classList.toggle("hidden", activeDiffView !== "changes");

    const beforeParas = splitParagraphsExact(DEMO_BEFORE_MD);
    const afterParas = splitParagraphsExact(DEMO_AFTER_MD);

    function buildProseNodes(container, paras) {
      container.innerHTML = "";
      paras.forEach((paraText, index) => {
        const p = document.createElement("p");
        p.className = "prose-para";
        const tags = DIFF_PARAGRAPH_TAGS[index] || [];
        if (activeDiffFocus !== "all") {
          if (tags.includes(activeDiffFocus)) {
            p.classList.add("highlight-" + activeDiffFocus);
          } else {
            p.classList.add("dimmed");
          }
        }
        const numSpan = document.createElement("span");
        numSpan.className = "prose-para-num";
        numSpan.textContent = "P" + (index + 1);
        p.appendChild(numSpan);
        p.appendChild(document.createTextNode(paraText));
        container.appendChild(p);
      });
    }

    buildProseNodes(beforeList, beforeParas);
    buildProseNodes(afterList, afterParas);

    const activeFocusObj = DIFF_FOCUS_OPTIONS.find((f) => f.id === activeDiffFocus) || DIFF_FOCUS_OPTIONS[0];
    insightBox.innerHTML = `<strong>聚焦亮点 · ${escapeHtml(activeFocusObj.label)}：</strong>${escapeHtml(activeFocusObj.insight)}`;

    const visibleSections = PARSED_CHANGES.sections.filter((sec) => {
      if (activeDiffFocus === "all") return true;
      return sec.category === activeDiffFocus || sec.category === "all";
    });

    structuredEl.innerHTML = visibleSections.map((sec) => {
      const itemsHtml = sec.entries.map((entry) => {
        const hintsHtml = entry.hints.map((h) => `<div class="change-hint">${escapeHtml(h)}</div>`).join("");
        return `<div class="change-item">${escapeHtml(entry.text)}${hintsHtml}</div>`;
      }).join("");
      return `
        <div class="change-group">
          <h3>
            <span>${escapeHtml(sec.heading)}</span>
            <span class="badge ${sec.category === "deai" ? "badge-accent" : sec.category === "dialogue" ? "badge-slate" : sec.category === "facts" ? "badge-warn" : ""}">${escapeHtml(sec.badge)}</span>
          </h3>
          ${itemsHtml || '<div class="field-hint">本类目无单独展开条目（0 处）。</div>'}
        </div>
      `;
    }).join("");

    rawChangesEl.textContent = DEMO_CHANGES_TXT;

    viewChipsEl.querySelectorAll("[data-diff-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDiffView = btn.dataset.diffView;
        renderDiffSection();
      });
    });

    focusChipsEl.querySelectorAll("[data-diff-focus]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDiffFocus = btn.dataset.diffFocus;
        renderDiffSection();
      });
    });
  }

  /* ==================== Tab 3: 83 张风格卡与首条请求生成器 ==================== */
  function parseManualCardIds(rawInput) {
    return rawInput
      .split(/[,，、\s]+/)
      .map((s) => s.trim())
      .filter(Boolean);
  }

  function addCardIdToBuilder(cardId) {
    const input = document.getElementById("reqCustomCards");
    if (!input) return;
    const currentIds = parseManualCardIds(input.value);
    if (!currentIds.includes(cardId)) {
      currentIds.push(cardId);
      input.value = currentIds.join("、");
    }
    const select = document.getElementById("reqComboSelect");
    if (select && (select.value === "none" || select.value === "auto")) {
      select.value = "custom";
    }
    activeReqMode = "draft-cards";
    renderRequestBuilder();
    showToast("已将 " + cardId + " 加入请求生成器");
  }

  function renderStyleLayers() {
    const gridEl = document.getElementById("layerGrid");
    const metaEl = document.getElementById("layerDetailMeta");
    const countEl = document.getElementById("layerCardsCount");
    const cardsGridEl = document.getElementById("layerCardsGrid");
    const searchEl = document.getElementById("cardSearchInput");
    if (!gridEl || !metaEl || !countEl || !cardsGridEl || !searchEl) return;

    const currentLayer = STYLE_LAYERS.find((l) => l.key === activeLayerKey) || STYLE_LAYERS[0];

    gridEl.innerHTML = STYLE_LAYERS.map((layer) => {
      const active = layer.key === currentLayer.key;
      return `
        <button type="button" class="layer-card ${active ? "active" : ""}" data-layer="${layer.key}" aria-pressed="${active}">
          <div class="layer-card-head">
            <span style="display:inline-flex; align-items:center; gap:7px;">
              <span class="layer-num">${escapeHtml(layer.num)}</span>
              <span class="layer-title">${escapeHtml(layer.name)}</span>
            </span>
            <span class="badge ${active ? "badge-accent" : ""}">${layer.count} 张</span>
          </div>
          <p class="layer-desc"><code>${escapeHtml(layer.en)}</code> · ${escapeHtml(layer.cap)}</p>
        </button>
      `;
    }).join("");

    metaEl.innerHTML = `
      <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
        <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <strong style="font-size:16px; color:var(--ink-strong);">${escapeHtml(currentLayer.name)}（<code>${escapeHtml(currentLayer.en)}</code>）</strong>
          <span class="badge badge-accent">${currentLayer.count} 张 · ${escapeHtml(currentLayer.cap)}</span>
        </div>
      </div>
      <p style="margin:0 0 6px; font-size:13.8px;">${escapeHtml(currentLayer.role)}</p>
      <p style="margin:0; font-size:13px; color:var(--muted);">${escapeHtml(currentLayer.r560Rule)}</p>
    `;

    const query = searchEl.value.trim().toLowerCase();
    const allCards = STYLE_CARDS_BY_LAYER[currentLayer.key] || [];
    const filtered = query
      ? allCards.filter(
          (c) =>
            c.name.toLowerCase().includes(query) ||
            c.scene.toLowerCase().includes(query) ||
            c.id.toLowerCase().includes(query)
        )
      : allCards;

    countEl.textContent = `显示 ${filtered.length} / ${allCards.length} 张`;

    if (filtered.length === 0) {
      cardsGridEl.innerHTML = '<div class="callout" style="grid-column:1 / -1;">本层未匹配到包含该关键词的风格卡，可清空搜索词或切换其他层查看。</div>';
    } else {
      cardsGridEl.innerHTML = filtered.map((card) => `
        <div class="style-card-item">
          <div>
            <div class="style-card-name">${escapeHtml(card.name)}</div>
            <div class="style-card-scene">${escapeHtml(card.scene)}</div>
          </div>
          <div class="style-card-foot">
            <code>${escapeHtml(card.id)}</code>
            <div style="display:flex; gap:5px;">
              <button type="button" class="btn btn-sm" data-copy-card="${escapeHtml(card.id)}" title="复制卡 ID">复制</button>
              <button type="button" class="btn btn-sm btn-primary" data-add-card="${escapeHtml(card.id)}" title="加入下方请求生成器">+ 选用</button>
            </div>
          </div>
        </div>
      `).join("");
    }

    gridEl.querySelectorAll("[data-layer]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeLayerKey = btn.dataset.layer;
        renderStyleLayers();
      });
    });

    cardsGridEl.querySelectorAll("[data-copy-card]").forEach((btn) => {
      btn.addEventListener("click", () => copyText(btn.dataset.copyCard, "已复制卡 ID：" + btn.dataset.copyCard));
    });

    cardsGridEl.querySelectorAll("[data-add-card]").forEach((btn) => {
      btn.addEventListener("click", () => addCardIdToBuilder(btn.dataset.addCard));
    });
  }

  function renderClassicCombos() {
    const comboGrid = document.getElementById("comboGrid");
    if (!comboGrid) return;

    comboGrid.innerHTML = CLASSIC_COMBOS.map((combo) => {
      const active = combo.id === activeComboId;
      const idsHtml = combo.cards.map((id) => `<code>${escapeHtml(id)}</code>`).join("");
      return `
        <button type="button" class="combo-card ${active ? "active" : ""}" data-combo="${combo.id}" aria-pressed="${active}">
          <div class="layer-card-head" style="margin-bottom:0;">
            <span class="layer-title">${escapeHtml(combo.title)}</span>
            <span class="badge ${active ? "badge-accent" : "badge-slate"}">${escapeHtml(combo.layers)}</span>
          </div>
          <div class="combo-ids">${idsHtml}</div>
          <p class="layer-desc">主要借：${escapeHtml(combo.focus)}</p>
        </button>
      `;
    }).join("");

    comboGrid.querySelectorAll("[data-combo]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const combo = CLASSIC_COMBOS.find((c) => c.id === btn.dataset.combo);
        if (!combo) return;
        activeComboId = combo.id;
        activeReqMode = "draft-cards";
        const select = document.getElementById("reqComboSelect");
        const customInput = document.getElementById("reqCustomCards");
        if (select) select.value = combo.id;
        if (customInput) customInput.value = combo.cards.join("、");
        renderClassicCombos();
        renderRequestBuilder();
        showToast("已将「" + combo.title + "」填入请求生成器");
      });
    });
  }

  function initComboSelectOptions() {
    const select = document.getElementById("reqComboSelect");
    if (!select) return;
    const options = [
      { value: "none", text: "不指定风格卡（纯润色 / 保持本书既有写法）" },
      { value: "auto", text: "让 AI 按四层上限自动对照 83 张索引挑卡" },
      { value: "custom", text: "使用下方手动指定的风格卡 ID" }
    ].concat(
      CLASSIC_COMBOS.map((c) => ({
        value: c.id,
        text: `经典组合：${c.title}（${c.cards.join(" + ")}）`
      }))
    );
    select.innerHTML = options.map((o) => `<option value="${escapeHtml(o.value)}">${escapeHtml(o.text)}</option>`).join("");
    select.value = "none";
  }

  function validateSelectedCards(cardIds) {
    const warnings = [];
    const layerCounts = { base: 0, voice: 0, device: 0, scene: 0 };
    const unknown = [];

    cardIds.forEach((id) => {
      const card = CARD_BY_ID[id];
      if (!card) {
        unknown.push(id);
      } else {
        layerCounts[card.layer] += 1;
      }
    });

    if (unknown.length > 0) {
      warnings.push("未在 83 张卡库中找到的 ID：" + unknown.join("、") + "（请核对拼写）");
    }
    if (layerCounts.base > 1) warnings.push("base 层超出每场上限 1 张（当前 " + layerCounts.base + " 张）");
    if (layerCounts.voice > 1) warnings.push("voice 层超出每场上限 1 张（当前 " + layerCounts.voice + " 张）");
    if (layerCounts.device > 1) warnings.push("device 层超出每场上限 1 张（当前 " + layerCounts.device + " 张）");
    if (layerCounts.scene > 2) warnings.push("scene 层超出每场上限 2 张（当前 " + layerCounts.scene + " 张）");

    MUTUAL_EXCLUSIONS.forEach(([a, b, reason]) => {
      if (cardIds.includes(a) && cardIds.includes(b)) {
        warnings.push(`互斥冲突：${a} 与 ${b} 不能同时加载（${reason}）`);
      }
    });

    return { warnings, layerCounts };
  }

  function renderRequestBuilder() {
    const modeChipsEl = document.getElementById("reqModeChips");
    const select = document.getElementById("reqComboSelect");
    const projectInput = document.getElementById("reqProjectName");
    const customInput = document.getElementById("reqCustomCards");
    const sideBySideEl = document.getElementById("reqSideBySide");
    const hasSampleEl = document.getElementById("reqHasSample");
    const summaryEl = document.getElementById("reqSummaryHint");
    const outputEl = document.getElementById("reqOutput");

    if (!modeChipsEl || !select || !projectInput || !customInput || !sideBySideEl || !hasSampleEl || !summaryEl || !outputEl) {
      return;
    }

    modeChipsEl.innerHTML = REQUEST_MODES.map((m) => {
      const active = m.id === activeReqMode;
      return `<button type="button" class="chip ${active ? "active" : ""}" data-req-mode="${m.id}" aria-pressed="${active}">${escapeHtml(m.label)}</button>`;
    }).join("");

    modeChipsEl.querySelectorAll("[data-req-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeReqMode = btn.dataset.reqMode;
        if (activeReqMode === "draft-cards" && select.value === "none") {
          select.value = "auto";
        }
        renderRequestBuilder();
      });
    });

    const comboVal = select.value;
    const matchedCombo = CLASSIC_COMBOS.find((c) => c.id === comboVal);
    const manualIds = parseManualCardIds(customInput.value);
    const activeIds = matchedCombo ? matchedCombo.cards : comboVal === "custom" ? manualIds : [];
    const projectLabel = projectInput.value.trim();
    const wantSideBySide = sideBySideEl.checked;
    const hasSample = hasSampleEl.checked;

    const lines = [];
    if (projectLabel) {
      lines.push(`【作品 / 场面】${projectLabel}`);
      lines.push("");
    }

    if (activeReqMode === "dialogue") {
      lines.push("请按小说写作工坊的方法改下面这段对白与节奏。");
      lines.push("保留两个人各自知道的事，也保留最后谈成的条件，不新增世界观或改掉既有事实。");
      lines.push("需要补说话人时用「某某说／问」或恢复主语，不为标明谁在说强添动作。");
    } else if (activeReqMode === "scene-deai") {
      lines.push("请按小说写作工坊的补现场与去 AI 味方法修订下面这段正文。");
      lines.push("补清站位、视线、声源和手头器物的移动，把空泛情绪总结或现成身体反应换成符合人物处境的具体动作。");
      lines.push("必须保住行动结果、人物掌握的线索与时间顺序，不要改写既定剧情。");
    } else if (activeReqMode === "draft-cards") {
      lines.push("请使用小说写作工坊（r5.60）起草本场新段。");
      if (activeIds.length > 0) {
        lines.push(`本场手动指定风格卡：${activeIds.join("、")}。`);
        if (matchedCombo) {
          lines.push(`主要借：${matchedCombo.focus}。`);
        }
        lines.push("只借表达与场面组织方向，不新增世界观、不改人物知情边界，不照搬卡片例句；如与我的原文或本书规则冲突，原文优先。");
      } else if (comboVal === "auto") {
        lines.push("先读我给的原文和本场目标，再对照 83 张风格卡索引：每层最多按上限选最适用的卡，对不上可以不选，不凑满。");
        lines.push("先说明选中的卡名、ID、所属层和理由，再按方向写；不照搬卡片例句。");
      } else {
        lines.push("这一场不加载风格卡，保持本书既有写法与人物口吻。");
      }
    } else if (activeReqMode === "outline") {
      lines.push(`本书《${projectLabel || "____"}》采用小说写作工坊长篇团队五步流程。`);
      lines.push("请先按目标平台与细分类型查同类榜单并拆代表样章，标明榜名、采样日期与定位依据，给出可选方向供我拍板；待我定方向后再排全书大纲与首卷卷纲。");
      lines.push("后续单章实行 V1 初稿 / V2 补现场 / V3 磨对白 / V4 只读审校分轨，仅在我明确采纳定稿后记入事实账。");
    }

    if (activeReqMode !== "draft-cards" && activeReqMode !== "outline") {
      if (activeIds.length > 0) {
        lines.push(`本场参考风格卡：${activeIds.join("、")}（如与原稿声音冲突，原稿优先，不照搬例句）。`);
      } else if (comboVal === "none") {
        lines.push("这一场不加载风格卡，保持本书既有写法，只在我授权范围内修改。");
      } else if (comboVal === "auto") {
        lines.push("如确有需要再对照 83 张风格卡索引，先报卡名、ID、层与理由，不凑满。");
      }
    }

    if (hasSample && activeReqMode !== "outline") {
      lines.push("说明：本书已有我的原文样本／本书文风卡，按 r5.60 规则默认不挑 base 与 voice 层，只看 scene 层（我明确点名的除外）。");
    }

    if (wantSideBySide) {
      if (activeReqMode === "outline") {
        lines.push("请把不同方向或关键取舍并排对比列出，最终方向与定稿权由我来选。");
      } else {
        lines.push("请把原句和改句并排给我，我来选；未经我明确采纳，不自动覆写原稿或更新事实账。");
      }
    }

    lines.push("");
    lines.push(activeReqMode === "outline" ? "〈在这里补充目标平台、读者群与你的初始构想〉" : "〈在这里贴原稿或本场细纲〉");

    outputEl.textContent = lines.join("\n");

    const validation = validateSelectedCards(activeIds);
    if (validation.warnings.length > 0) {
      summaryEl.className = "callout callout-danger section";
      summaryEl.innerHTML = `<strong>风格卡校验提醒：</strong>${escapeHtml(validation.warnings.join("；"))}`;
    } else if (activeIds.length > 0) {
      const lc = validation.layerCounts;
      summaryEl.className = "callout callout-ok section";
      summaryEl.innerHTML = `<strong>校验通过：</strong>当前已选 ${activeIds.length} 张卡（base ${lc.base}/1 · voice ${lc.voice}/1 · device ${lc.device}/1 · scene ${lc.scene}/2），未触犯已知互斥规则。`;
    } else {
      summaryEl.className = "callout section";
      summaryEl.innerHTML =
        comboVal === "auto"
          ? "<strong>自动挑卡模式：</strong>AI 将按四层上限先报卡名、ID、层与理由，不凑满。"
          : "<strong>纯原稿声音模式：</strong>不加载风格卡，仅在授权范围内修订或按流程规划。";
    }
  }

  /* ==================== Tab 4: 分平台命令切换 ==================== */
  function renderOsSection() {
    const chipsEl = document.getElementById("osChips");
    const installEl = document.getElementById("osInstallCmd");
    const wbEl = document.getElementById("osWorkbenchCmd");
    const handoffEl = document.getElementById("osHandoffCmd");
    const notesEl = document.getElementById("osNotes");
    if (!chipsEl || !installEl || !wbEl || !handoffEl || !notesEl) return;

    const current = OS_CONFIGS.find((o) => o.id === activeOsId) || OS_CONFIGS[0];

    chipsEl.innerHTML = OS_CONFIGS.map((o) => {
      const active = o.id === current.id;
      return `<button type="button" class="chip ${active ? "active" : ""}" data-os="${o.id}" aria-pressed="${active}">${escapeHtml(o.label)}</button>`;
    }).join("");

    installEl.textContent = current.installCmd;
    wbEl.textContent = current.workbenchCmd;
    handoffEl.textContent = current.handoffCmd;
    notesEl.textContent = current.notes;

    chipsEl.querySelectorAll("[data-os]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeOsId = btn.dataset.os;
        renderOsSection();
      });
    });
  }

  /* ==================== 初始化入口 ==================== */
  function init() {
    initTheme();
    initTabKeyboardNav();

    if (typeof window !== "undefined" && window.location && window.location.protocol === "file:") {
      document.querySelectorAll("a[data-local-href]").forEach((anchor) => {
        anchor.setAttribute("href", anchor.dataset.localHref);
        anchor.removeAttribute("target");
      });
    }

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    document.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jump));
    });

    renderWorkflowExplorer();
    renderDiffSection();

    const copyBeforeBtn = document.getElementById("copyBeforeBtn");
    const copyAfterBtn = document.getElementById("copyAfterBtn");
    const copyChangesBtn = document.getElementById("copyChangesBtn");
    if (copyBeforeBtn) copyBeforeBtn.addEventListener("click", () => copyText(DEMO_BEFORE_MD, "已复制原稿 before.md"));
    if (copyAfterBtn) copyAfterBtn.addEventListener("click", () => copyText(DEMO_AFTER_MD, "已复制修订稿 after.md"));
    if (copyChangesBtn) copyChangesBtn.addEventListener("click", () => copyText(DEMO_CHANGES_TXT, "已复制 changes.txt 原文"));

    initComboSelectOptions();
    renderStyleLayers();
    renderClassicCombos();
    renderRequestBuilder();

    const searchInput = document.getElementById("cardSearchInput");
    if (searchInput) searchInput.addEventListener("input", renderStyleLayers);

    const reqComboSelect = document.getElementById("reqComboSelect");
    const reqCustomCards = document.getElementById("reqCustomCards");
    const reqProjectName = document.getElementById("reqProjectName");
    const reqSideBySide = document.getElementById("reqSideBySide");
    const reqHasSample = document.getElementById("reqHasSample");

    if (reqComboSelect) {
      reqComboSelect.addEventListener("change", () => {
        const combo = CLASSIC_COMBOS.find((c) => c.id === reqComboSelect.value);
        if (combo) {
          activeComboId = combo.id;
          if (reqCustomCards) reqCustomCards.value = combo.cards.join("、");
        } else {
          activeComboId = "";
          if (reqComboSelect.value !== "custom" && reqCustomCards) {
            reqCustomCards.value = "";
          }
        }
        renderClassicCombos();
        renderRequestBuilder();
      });
    }

    if (reqCustomCards) {
      reqCustomCards.addEventListener("input", () => {
        const ids = parseManualCardIds(reqCustomCards.value);
        if (ids.length > 0 && reqComboSelect && reqComboSelect.value !== "custom") {
          activeComboId = "";
          reqComboSelect.value = "custom";
          renderClassicCombos();
        }
        renderRequestBuilder();
      });
    }

    [reqProjectName, reqSideBySide, reqHasSample].forEach((el) => {
      if (el) {
        el.addEventListener("input", renderRequestBuilder);
        el.addEventListener("change", renderRequestBuilder);
      }
    });

    const copyReqBtn = document.getElementById("copyRequestBtn");
    const resetReqBtn = document.getElementById("resetRequestBtn");
    if (copyReqBtn) {
      copyReqBtn.addEventListener("click", () => {
        const out = document.getElementById("reqOutput");
        if (out) copyText(out.textContent, "已复制首条请求");
      });
    }
    if (resetReqBtn) {
      resetReqBtn.addEventListener("click", () => {
        activeReqMode = "dialogue";
        activeComboId = "";
        if (reqComboSelect) reqComboSelect.value = "none";
        if (reqProjectName) reqProjectName.value = "";
        if (reqCustomCards) reqCustomCards.value = "";
        if (reqSideBySide) reqSideBySide.checked = true;
        if (reqHasSample) reqHasSample.checked = false;
        renderClassicCombos();
        renderRequestBuilder();
        showToast("已恢复默认起手请求");
      });
    }

    renderOsSection();
    const copyInstallBtn = document.getElementById("copyInstallCmdBtn");
    const copyWbBtn = document.getElementById("copyWorkbenchCmdBtn");
    const copyHandoffBtn = document.getElementById("copyHandoffCmdBtn");
    const copyPortableShaBtn = document.getElementById("copyPortableShaBtn");
    const copyZipShaBtn = document.getElementById("copyZipShaBtn");

    if (copyInstallBtn) {
      copyInstallBtn.addEventListener("click", () => {
        const el = document.getElementById("osInstallCmd");
        if (el) copyText(el.textContent, "已复制安装命令");
      });
    }
    if (copyWbBtn) {
      copyWbBtn.addEventListener("click", () => {
        const el = document.getElementById("osWorkbenchCmd");
        if (el) copyText(el.textContent, "已复制工作台启动命令");
      });
    }
    if (copyHandoffBtn) {
      copyHandoffBtn.addEventListener("click", () => {
        const el = document.getElementById("osHandoffCmd");
        if (el) copyText(el.textContent, "已复制交接检查与校验命令");
      });
    }
    if (copyPortableShaBtn) {
      copyPortableShaBtn.addEventListener("click", () => copyText(PORTABLE_SHA256, "已复制便携版 SHA-256"));
    }
    if (copyZipShaBtn) {
      copyZipShaBtn.addEventListener("click", () => copyText(ZIP_SHA256, "已复制完整包 ZIP SHA-256"));
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      RELEASE_VERSION,
      DEMO_BEFORE_MD,
      DEMO_AFTER_MD,
      DEMO_CHANGES_TXT,
      STYLE_CARDS_BY_LAYER,
      CLASSIC_COMBOS,
      parseChangesReport,
      validateSelectedCards
    };
  } else if (typeof document !== "undefined") {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
