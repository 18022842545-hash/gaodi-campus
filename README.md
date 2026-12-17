# 重返茂名一中 · 晴日校园

**高地校区 · 校服奶蛙 · 第 23 版**　｜　Godot 4.4.1　｜　Windows x64

上课铃响了。你可以冲回教室，也可以跟同学溜去广播站。要是刚好撞上严主任，先想好怎么解释。

[**下载 Windows 游戏**](https://github.com/18022842545-hash/gaodi-campus/releases/download/v23.0.0/GaodiCampus-v23.0.0-Windows-x64.zip)　·　[**149 张原尺寸图片**](https://github.com/18022842545-hash/gaodi-campus/releases/download/v23.0.0/GaodiCampus-v23.0.0-Images.zip)　·　[**10 个 Blender 工程**](https://github.com/18022842545-hash/gaodi-campus/releases/download/v23.0.0/GaodiCampus-v23.0.0-Blender.zip)　·　[版本与校验值](https://github.com/18022842545-hash/gaodi-campus/releases/tag/v23.0.0)

![《笑场》里的九位角色在图书馆前，Godot 实机画面](docs/gallery/cast.png)

## 从师陶苑出发

完整解压 Windows 压缩包，双击 **GaodiCampus.exe**。保留旁边的 mods 文件夹。进游戏后从师陶苑东门出发。想看奶蛙动作，先按 **F2** 回主菜单，再按 **F3**。按 Tab 换同学，按回车回菜单。

| 想做什么 | 操作 |
| --- | --- |
| 走进八人宿舍 | WASD 走向玻璃门，鼠标看方向。E 进楼，J 进入八人间。穿过宿舍到阳台，J 返回，X 出楼 |
| 去饭堂和教学楼 | G 选场馆，L 查楼层和房间，F 切换公共区与走廊。教学楼里用 E 开门，M 看教室地图 |
| 玩《笑场》 | F2 后按 6。跟着铃声过一天，选择上课、迟到、旷课或早退。Esc 暂停 |
| 玩《画外的你》 | F2 后按 1。空格互动，Tab 查看手记 |
| 骑车巡逻 | 在室外按 F5，W 加速，A/D 转向，S 刹车，靠近目标按 E 或空格 |
| 看南门街景 | F6 去海心路。T 换时段，F9 切换阵雨，F8 切换画质，H 隐藏界面 |
| 和朋友跑定向赛 | F10 打开同游，Shift + F4 换路线，F4 发起或报名。[联机步骤](docs/联机.md) |

| 课堂传纸条 | 迟到碰上主任 |
| --- | --- |
| ![教室](docs/gallery/class.png) | ![迟到](docs/gallery/late.png) |
| **八人间** | **抱朴园饭堂** |
| ![宿舍与风扇](docs/gallery/dorm.png) | ![圆厅饭堂](docs/gallery/canteen.png) |

以上是 Godot 实机画面。当前有 9 排教学楼、225 间教室，以及 16 处场馆的 28 个入口。场馆通过门口切换室内，部分房间共用样板。门卫岗亭和远景楼群未开放，南门店摊只能参观。《笑场》目前做到校园一天。

## 师陶苑和全校的 Blender 工程

![师陶苑，Blender Cycles 离线渲染，首版光影复原验证](docs/gallery/shitao.png)

上图是首版光影的 1080p 重建验证图。下载[完整图集](https://github.com/18022842545-hash/gaodi-campus/releases/download/v23.0.0/GaodiCampus-v23.0.0-Images.zip)后打开「01-校园渲染」可看首版 **3840 × 2160、16 位 PNG**。同机位也有 [Godot 游戏实机图](docs/gallery/gate.png)。

| 高地校区全景 · Blender | 博学广场 · Blender |
| --- | --- |
| ![全景](docs/gallery/campus.png) | ![广场](docs/gallery/plaza.png) |

[查看完整图片清单](docs/gallery/images.csv)　·　[建模脚本、贴图和重建方法](blender/README.md)　·　[奶蛙大笑特写](docs/gallery/laugh.png)　·　[游戏主菜单](docs/menu.png)

## 我想加玩法

- **无需写代码**。双击解压目录里的 [共创工具.html](共创工具.html)，点选路线或写封来信。把生成的 JSON 放进 [mods](mods) 后重启游戏。定向赛只要房主装路线，客人进房就能参赛。来信只在安装它的电脑显示。
- **改游戏机制**。用 Godot 打开 [game/project.godot](game/project.godot)，在自己的副本里添加玩法。新机制需要参与者使用兼容的游戏版本。详见[模组例子和入口](docs/共创.md)。
- **分享给大家**。可以直接分享自己写的 JSON。想收进主版本，先 Fork 本仓库，再提交 Pull Request。详见[参与方法](CONTRIBUTING.md)。

## 我想从源码运行

下载或克隆整个仓库，保留 game、mods、server 的相对位置。用 [Godot 4.4.1 标准版](https://godotengine.org/download/archive/4.4.1-stable/) 导入 game/project.godot，等首次素材导入完成后按 F5。仓库自带游戏运行所需的模型数据和贴图。Windows 导出还需安装对应版本的导出模板。构建和测试步骤见[开发说明](docs/开发.md)。

本版支持朋友自建房间。仓库没有常驻游戏服。定向赛的路线、站点进度、计时和名次由房间同步。剧情、巡逻目标与奖励、到访和读书存档仍各自保留。房间适合互相信任的几个人测试。

## 项目说明与许可

这是以茂名市第一中学高地校区为背景的非官方同人作品。建筑、道路和室内布局含推测，游戏中的人物与事件均属虚构。开源版使用独立存档 GaodiCampus23Open。

项目原创代码和可授权的自制资源按 [MIT](LICENSE) 提供。第三方角色形象不包含在 MIT 授权范围内。地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，适用 ODbL 1.0。奶蛙、动捕、模型、地形与引擎的具体来源见[资料与许可](credits/README.md)。
