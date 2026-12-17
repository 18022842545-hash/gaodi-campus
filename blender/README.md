# 校园建模与离线渲染

[下载已经组装好的 10 个 Blender 工程](https://github.com/18022842545-hash/gaodi-campus/releases/download/v23.0.0/GaodiCampus-v23.0.0-Blender.zip)。使用 Blender 5.3 打开压缩包中 blender 目录下的文件。工程已内嵌所需贴图。游戏独立使用 Godot，运行游戏无需安装 Blender。

| 文件 | 可以编辑的内容 |
| --- | --- |
| campus/Gaodi.blend | 整校建筑、地形、植物、广场题字、相机和十段镜头标记 |
| shitao/Courtyard.blend | 师陶苑首版光影重建，4K 相机，门厅题字按本机字形重新生成 |
| shitao/Shitao.blend | 更新后的树冠、铺地、门窗和立面细节 |
| classmates/Classmate.blend | 校服奶蛙，18 根骨骼，5 段动作，时间轴共 400 帧 |
| classmates/Uniforms.blend | 八种同学造型 |
| classmates/PondPatrol.blend | 骑手、车身和车轮 |
| dorm/dorm2.blend | 八个床位、中央风扇和阳台 |
| canteen/canteen2.blend | 抱朴园圆厅、窗口和饭菜 |
| southgate/southgate.blend | 南门外小卖部、手抓饼摊和食材 |
| plants/plants.blend | 树、灌木、绿篱、睡莲及远景版本 |

## 从源码构建

仓库保存生成脚本、基础几何库和纹理。**先复制到工作目录**，生成过程会写入脚本所在目录，可能覆盖已有的同名输出。下列命令从仓库根目录或 Blender 包的根目录执行。用 Blender 5.3 自带的 Python 运行建模脚本。这里的 --save 只保存场景，渲染可在 Blender 中按 F12 单独执行。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/campus/make_letters.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/campus/campus.py -- --save
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/shitao/courtyard.py -- --save
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/shitao/build.py -- --save
```

campus/sitewide.blend 和 shitao/architecture.blend 是构建脚本读取的几何库。全校题字的内容和位置在 [placement.json](campus/placement.json)。在 Windows 上优先使用本机楷体和华文行楷，其他系统可给 make_letters.py 追加 -- --font 字体文件路径，并为师陶苑设置 CAMPUS_KAITI 环境变量。缺少字体时可以跳过题字步骤，生成的场景会留空相应位置。下载包里的成品场景已经带题字。

## 角色和室内

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/classmates/school.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/classmates/rider.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/classmates/bake.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/dorm/dorm2_build.py -- --no-render
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/canteen/build_canteen2.py -- --no-render
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/southgate/build_southgate.py -- --no-render
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/plants/build_plants.py -- --no-render
```

角色输出位于 classmates/build，游戏使用 game/art/npc5 下的动作。要重新转换动捕，请自行从 [CMU](https://mocap.cs.cmu.edu/) 获取 02.asf、02_01.amc、02_03.amc 放入 classmates/mocap，安装 NumPy 和 SciPy，用 Python 运行 classmates/motion.py。capture.py 会核对输入文件哈希。

宿舍、饭堂和街摊保留制作好的纹理。如需重新生成标牌和布料，部分工具需要本机 Windows 字体、Python、Pillow 和 NumPy。运行 game 中的 GLB 不依赖这些工具。各模型的 check 脚本在对应场景打开后运行。宿舍用 verify_dorm.py 同时复查相邻的 dorm2.glb。

原创代码、图片和第三方角色适用的范围见[资料与许可](../credits/README.md)。
