# 资料与许可

本游戏为民间创作。场景及玩法有模拟和虚构成分。学校名称用于指明场景参考对象，项目许可不授予校名、校徽等标志的商标权、任何人的肖像权或校方背书。

## 项目原创内容

自制的代码、文案、合成音效与歌曲、程序化几何、贴图及工具按 [MIT](../LICENSE) 提供。复用时请保留版权和许可声明。以下第三方内容按各自条款提供。混合资源中的原有第三方部分不因打包转换而改变许可。

## 校服奶蛙与角色动作

这是一款免费的校园同人游戏。校服奶蛙的三维网格、服装、骨骼、表情和骑手由本项目脚本生成。造型参考了提供的校服形象及 [Milk-Frog](https://github.com/TarelX/Milk-Frog) 和 [NaiWa-Universe](https://github.com/WencueCryforme/NaiWa-Universe) 收录的公开图像。仓库没有打包这些参考原图。项目的 MIT 许可只涵盖贡献者有权许可的原创部分，不包含第三方角色形象、商标及其他在先权利。项目没有取得对奶蛙形象的商业授权，也不提供这类授权。角色相关模型、场景和插图仅随非商业同人作品展示，请勿据此推断可以将角色商用或另行授权。参阅[形象来源与授权说明](https://naiwa.meme/wiki/naiwa-license/)。

走路和慢跑使用 [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) 的 02_01 与 02_03，经重定向后适配校服角色。捧腹笑、转身、坐姿、阅读、待机由脚本生成。只附游戏使用的动作数据和转换工具。[动捕库使用说明](https://mocap.cs.cmu.edu/faqs.php)

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## 建模与图片

校园、门厅、饭堂、宿舍、植物和店摊由脚本和建模工程制作。图集里的离线渲染和游戏截图分别标注。题字和标牌保留在具体场景与贴图中，未提供用于制作这些标牌的系统字体文件。重新生成题字时需使用本机有权使用的字体。游戏内的模拟店名、价格、陈设和取餐情节不代表现实商户。

## 地图与地形

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。[校区轮廓](https://www.openstreetmap.org/way/691208272)、[道路](https://www.openstreetmap.org/way/691208263)等经过筛选和本地坐标投影。数据副本为 [footprints.json](footprints.json) 和 [local_ways10.json](local_ways10.json)，以及其中派生的地理数据，按 [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供。坐标系为游戏用局部米制，X 向东，Y 向北。

周边地形参考 [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)，经过重采样、平滑和近景衔接。全球 GMTED2010 和 SRTM 数据由美国地质调查局 USGS 提供，全球 ETOPO1 数据由 NOAA 提供。[Tilezen 署名说明](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)。坡度、高程、道路宽度与建筑尺寸未经现场测量。

## 天空、植被和地表

Poly Haven 的 [Kloofendal 天空](https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky)、[草地](https://polyhaven.com/a/leafy_grass)、[岩石](https://polyhaven.com/a/rock_face_03)、[混凝土](https://polyhaven.com/a/concrete_wall_004)、[砂石](https://polyhaven.com/a/coast_sand_rocks_02)等素材使用 [CC0](https://polyhaven.com/license)。枝叶、灌木与草本素材见 [CC0.txt](CC0.txt)。场景采用了转换后的几何数据和贴图。

## 引擎

Godot Engine 4.4.1 使用 MIT 许可。[Godot 许可文本](Godot-LICENSE.txt) · [Godot 包含的第三方组件声明](Godot-COPYRIGHT.txt)。

## 外观参考

[图书馆外观](https://www.mmpt.edu.cn/info/1072/13995.htm)、[教学楼活动](https://site.gdupt.edu.cn/lxy/info/1116/5658.htm)以及[教室桌椅参考](https://www.thepaper.cn/newsDetail_forward_7349591)用于理解外观。外部报道、图像和影片的权利保留给原作者。游戏里的同学、教室陈设、藏书、各室内布局以及校外街景有原创设计成分。
