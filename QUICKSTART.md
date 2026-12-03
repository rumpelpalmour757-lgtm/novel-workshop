# 快速上手：安装、升级与退回

这一页只讲用安装器 `install.py` 装、升级、退回旧版，以及退回以后到哪里取回记录。怎样开始写、示例请求、可选模块，见[详细用法](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/usage.md)；只在聊天里用单文件的，用不到这一页（见同目录 [README.md](README.md)）。

r5.61 删掉了包根目录的 `QUICKSTART.md`，可技能里的说明页还让你来这里看升级和退回的细节；r5.62 把这一页的安装部分放回来，其余几页（`USAGE.md`、`EXAMPLES.md`、`CHANGELOG.md`）没有放回，内容在仓库的 `docs/` 下。下面照 r5.60 那一页的“可选：使用本地安装脚本”改写，按 r5.61、r5.62 安装器实际怎样做改对了。

## 可选：使用本地安装脚本

仅在你已安装 Python 3.9 或更新版本、希望将技能放入本地目录时使用。在解压后的交付包目录（或者下载下来的仓库根目录：r5.61 起没有 `PACKAGE-MANIFEST.json` 时，安装器现场扫一遍 `skills/` 当作包的内容）打开终端，先预览：

```text
python install.py --dry-run
```

默认目标是安装器里写定的一个宿主技能目录（`python install.py --help` 里 `--dest` 那一行写着是哪个）。你的宿主用别的目录的，用 `--dest` 指过去：

```text
python install.py --dest "你的技能目录" --dry-run
```

检查预览结果后，去掉 `--dry-run` 执行。安装器遇到同名且内容不同的技能会停止，不会覆盖；内容相同则跳过。

r5.61 加了两个选项：`python install.py --status` 只读地列出各个宿主技能目录里装的是不是这一版，什么都不改；`--all-detected` 对安装器认得的几个宿主技能目录（存在的才算）各装或各升级一次，不能和 `--dest` 一起用。原生 Windows、macOS 上这两个选项和下面的升级、退回都没有在真机上跑过，未验证。

有的平台把导入的技能放在系统分配的目录里：目录名是平台给的编号，不叫 `novel-workshop`，里面还有平台自己的元数据文件。`install.py` 按固定名称在 `--dest` 下建 `novel-workshop/`、`darwin-novel-workshop/`，不会更新平台正在调用的那一份；在这类平台上只跑默认命令，不能说加载的版本已经换了。升级时用平台自己的更新或重新导入；要手动替换，先把平台登记的那两个目录整份备份，再把新版两个目录里的文件拷进去，平台的元数据文件留着不动；`novel-workshop` 里的 `assets/project-packs/`（作者改法累计 `_author/` 和你的作品资料）也留着，不要删。换完核对：挑一个这一版改过的文件，在平台目录里算它的 sha256，和交付包 `PACKAGE-MANIFEST.json` 里同一文件记的对上，才算装上了，例如 `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" 文件路径`；再开一个新对话用。

已有作品资料或章节进度时，先核对包的版本和项目记录。不加 `--upgrade` 时，安装器遇到内容不同的旧版会停下，什么都不装；加了 `--upgrade` 才把旧技能目录整份移进备份目录，再换上包里的目录，装着的 `assets/project-packs/` 带进新版（见下）。商业交付版只附通用文件，不带 `assets/project-packs/` 里的任何文件；项目资料与状态请继续使用作品目录中的现行版本。

已经装过旧版、要换成本版时，用 `--upgrade`：

```text
python install.py --upgrade --dry-run
python install.py --upgrade
```

先看 `--dry-run` 的输出：`destination` 应当是你实际在用的那个技能目录；`skills` 里每个技能的 `action` 应当是 `upgrade`，内容和新包一样的写 `unchanged`。写 `install` 说明这个目录里原来没有装过它，多半是目录指错了。

旧版先被完整移到目标目录下的 `.novel-workshop-backups/<时间>/`，校验通过后才装新版；中途出错会把旧版放回原处。

**你的记录跟着升级。** 作者改法累计放在技能目录的 `novel-workshop/assets/project-packs/_author/`（`correction-register.md`、`correction-history.md`），你放进 `assets/project-packs/` 的作品资料也在这个文件夹里。`--upgrade` 先把装着的这个文件夹整个复制进新版，每个文件核一次 SHA-256，再换上新版；预览里 `novel-workshop` 一项的 `carried` 列出要带过去的文件。商业交付版不带这个文件夹里的任何文件，换包不会拿空白文件盖掉你的记录。升级成功以后，以技能目录里的那份为准，备份里那份只是升级那一刻的快照。

新包在 `assets/project-packs/` 下也带了同名文件、内容又不一样的（比如带着自己 `_author/` 的包；一边是文件、另一边同名的是文件夹，或者名字只差大小写的，也算），安装器在写任何东西以前停下：不做备份，什么都不换，列出这些文件，退出码是 1；`--dry-run` 也一样列出（`conflicts`），退出码也是 1。明确选一边再运行：

```text
python install.py --upgrade --keep installed
python install.py --upgrade --keep package
```

`--keep installed` 留装着的那一份，带进新版，新包里的同名文件不装（仍在新包里）；`--keep package` 装新包里的那一份，装着的那一份只留在备份里。`--keep` 一次对所有对不上的文件选同一边，不能逐个文件选；要逐个选，先选一边，再从备份或新包里手动复制。两边都记了新内容的，选哪一边都会丢另一边，要手动合并。

已经是这一版的（`assets/project-packs/` 和 `assets/style-packs/` 以外的文件都和本包一致），加不加 `--upgrade` 都不换，也不做备份；`assets/project-packs/` 里多了你的记录、`assets/style-packs/` 里装着风格包，都不算不一致。新包在 `assets/project-packs/` 带了、装着的里面没有的文件，照装在你的文件旁边，不盖掉任何东西，装完逐个核哈希，预览和结果里列在 `added` 下。两边都有、内容对不上的，照上面停下。

升级过程中，装着的技能目录或某个要带的文件变了（比如工坊正好往记录里写了一条），安装器停下，什么也不换，旧版照旧在原处。新版放到原处以后、安装器核对完以前，工坊才往新版里写了一条的，安装器把旧版放回原处，新版整份留在这次的备份目录里（报错写明在哪），那一条要从那里取回。`assets/project-packs/` 里有符号链接或目录联接（junction）的，安装器停下，什么都不改：先把链接换成它指向的文件夹或文件，或者挪出去，再运行。

**风格包（r5.62）。** r5.60 和更早的包把两个风格包放在技能目录的 `assets/style-packs/` 里；r5.61 起挪到包根目录的 `optional/style-packs/`，加 `--include-style-packs` 才装进 `novel-workshop/assets/style-packs/`。r5.61 的安装器在这里有缺陷：从 r5.60 直接 `--upgrade`、不加 `--include-style-packs` 的，风格包随旧版进了备份，新版里没有，也不提示；用 r5.61 装过风格包以后再运行安装器，会报 “Existing skill differs”。r5.62 起：

- 判断“是不是这一版”时不看 `assets/style-packs/` 里的文件，装过风格包以后再运行，照常是 `unchanged`。
- `--upgrade` 不加 `--include-style-packs` 时，装着的风格包逐个核 SHA-256 带进新版，命令行写明带了几份、和本包 `optional/style-packs/` 里的是否一样；`--dry-run` 也写（报告里是 `style_packs_carried`）。旧版连同风格包另有一份在备份里。
- 加 `--include-style-packs` 时，装本包的风格包；装着的和本包不一样的，先整份移进 `.novel-workshop-backups/<时间>/novel-workshop-style-packs/`，不删。升级时加了它的，旧的那份随旧版留在备份里（`.novel-workshop-backups/<时间>/novel-workshop/assets/style-packs/`，报告里是 `style_packs_in_backup`），不另外移动；`--dry-run` 也照这样写。
- 用 r5.61 升级时已经丢了风格包的，从那次的备份 `.novel-workshop-backups/<时间>/novel-workshop/assets/style-packs/` 取回，或者用本包运行 `python install.py --upgrade --include-style-packs`（装着的是 r5.61，和本包不是同一版，不加 `--upgrade` 安装器会报 “Existing skill differs” 停下）。

以上在 Linux 的临时目录里用合成的旧版（当前技能目录加 r5.60 那样放的风格包）跑过，原生 Windows、macOS 上未验证。

照 r5.55 的说法把改法累计放到了技能目录以外（作者档案那里）的：升级到这一版以后，工坊看到了会先问你一句，你同意了才挪回 `assets/project-packs/_author/`，原处只留一句挪去了哪里（或者照你说的删掉），不留两份。r5.55 升级时被移进备份、一直没取回的，在 `.novel-workshop-backups/<时间>/novel-workshop/assets/project-packs/_author/`。

**整包上传、不用 `install.py` 的。**

- 没有 Python：换新包以前，把旧包里的 `skills/novel-workshop/assets/project-packs/` 整个复制到新包的 `skills/novel-workshop/assets/project-packs/`，再上传新包的技能目录。新包自己带着 `_author/` 的（比如自用包），复制以前先对一下两边的 `_author/`，不要直接盖；两边都有新内容的，要合并。复制以后，这个新包文件夹就不能再用它自带的 `install.py` 装了：安装器只装包里自己的文件，会停下，要先把复制进去的移出包文件夹（只多出包里没有的文件时，它点名是哪些；盖掉了包里自带的同名文件时，它说包文件夹里的 `assets/project-packs/` 被改过）。
- 有 Python、不想手抄：运行 `python <新包>/install.py --upgrade --dest "<放着旧 novel-workshop 文件夹的那个文件夹>"`，比如旧包解压出来的 `skills/`。它在原处换成新版，带上记录并逐个核哈希；旧版整份进那个文件夹下的 `.novel-workshop-backups/<时间>/`。然后上传那里的 `novel-workshop` 文件夹，不要把 `.novel-workshop-backups` 一起传。

**导出。** 在技能目录用 `scripts/export_portable.py` 导出个人迁移包时，默认不带 `assets/project-packs/`（作品资料和 `_author/` 都不带），命令行会说有几份没带；要带上，加 `--include-projects`，只进文件夹版，便携单文件不展开。只开了改法累计、没有作品资料的，也能用 `--include-projects`。`--mode sale` 一律不带。换账户、换环境时，用加了 `--include-projects` 的文件夹版，或者把 `_author/` 另外带上。

**交付记录。** 从 r5.60 或更早升到 r5.61 或更新的版本，以前用交付门脚本记下的整章交付记录显示 `MECHANICAL=STALE`、`EDITORIAL=STALE`（交付记录绑定的五个检查脚本里，r5.61 改了 `workflow_guard.py` 和 `project_state.py`，作者在 r5.62 认可了这两处改动）；`AUTHOR=ACCEPTED` 不变。没有“重新登记”的命令：要让两项回来，`reserve` 一轮再 `record`，占一轮复查额度；原样重交旧审稿只是把旧结论绑到新脚本上，不等于按新方法重读过，交付说明里写清是哪一种；额度用完的报 `BUDGET_EXHAUSTED`，两项就一直是 STALE，交付时照实写。细节见[详细用法](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/usage.md#升级与回退)和[版本、下载与来源](https://github.com/rumpelpalmour757-lgtm/novel-workshop/blob/main/docs/versions.md)。从交付过的 `2026-11-11-r5.53-candidate`、`2026-11-13-r5.54-candidate` 升上来的，交付记录也读成 STALE（`prose_lint.py` 在合并候选里改过），办法相同。只在聊天里用、没跑过交付门脚本的，没有这回事。

想回到旧版：旧包是 r5 或更新的版本时，最稳妥的是运行旧包的 `python install.py --upgrade`，它和升级时一样，只替换内容不同的技能，替换前先把现装的版本备份。手动回退时，先看这次的备份目录 `.novel-workshop-backups/<时间>/` 里有哪几个技能目录：升级时只替换了这几个。把目标目录里与它们同名的目录移走，再把备份里的移回原处；备份里没有的技能升级时没有动过（内容没变），留在原处，不要移走。升级前没装、这次才新装上的技能，备份里也没有，想完全回到升级前就把它移走。升级时打印的结果里，每个技能的 `action` 写着 `unchanged`（没变）、`upgrade`（已备份并替换）或 `install`（新装）。r4.3、r4.1 等更早的包没有 `--upgrade`，要先把已装的两个目录移到别处，再运行旧包的 `python install.py`，它会把两个技能都装成旧版。

退回 r5.60 或更早：r5.61 以后记下的交付记录在那边也显示 STALE；r5.60 不认识收回采纳（`retract`），用 r5.61 以后收回过采纳的章，在 r5.60 下又显示 `AUTHOR=ACCEPTED`，退回以前把收回过的章记下来，退回以后不要照 r5.60 的显示说“定本”。r5.60 的包自己在技能目录里带着风格包，退回以后风格包是 r5.60 那一份。退回 r5.61：r5.61 的安装器 `--upgrade` 会把装着的风格包留在备份里（上面说的缺陷），要用风格包的，用 r5.61 的安装器运行 `python install.py --upgrade --include-style-packs`（两个选项都要加）。

**退回时你的记录在哪。**

- 旧包是 r5.56 或以后的：运行旧包的 `python install.py --upgrade`，记录照样带进旧版，较新的一版整份留在备份里。
- 旧包是 r5.55 或更早的：那时的安装器不带这份记录，退回以后技能目录里没有 `assets/project-packs/`。记录在这次退回新生成的备份里：`<安装位置>/.novel-workshop-backups/<时间>/novel-workshop/assets/project-packs/`，取最新的那个时间文件夹，那是退回那一刻的记录。
  - 退回 r5.55 的：r5.55 从作者档案读这份记录，不读技能目录里的。要在 r5.55 里接着用，照 r5.55 的说明页（`references/author-preferences.md`“作者改法累计”）把 `_author/` 里的两份放到作者档案那里。以后再升级到 r5.56 或更新的版本，工坊看到了会先问你一句再挪回技能目录（见上面）。
  - 退回 r5.54 或更早的：把这个 `project-packs` 文件夹复制回 `<安装位置>/novel-workshop/assets/`；以后再用 r5.56 或更新的包升级时，这些文件会被带过去。
  - 复制回技能目录以后，旧包的 `install.py` 不加 `--upgrade` 再运行会报 “Existing skill differs”（r5.55 的安装器是这样，更早的没有逐个试过）。不要照它的提示加 `--upgrade` 再装同一个旧包：那样会把整个技能目录连同记录再移进备份。
- 手动回退（把备份里的目录移回原处）的：备份里的 `assets/project-packs/` 是升级那一刻的，之后记下的只在现装的那份里。移走现装的目录以前，先把它的 `assets/project-packs/` 另存一份，旧版放回原处以后再复制进去。

只有需要开发辅助功能时，才追加 `--include-dev`，例如：

```text
python install.py --include-dev --dry-run
```

该选项额外安装 `optional/` 下的可选开发扩展（第三方组件，说明见 [optional/README.md](optional/README.md)）。它用于辅助功能开发，不生成小说；其后续开发与服务配置应按扩展说明单独处理。
