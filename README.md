# Super Mario Bros（Pygame 学习克隆）

用 Python / Pygame 写的横版平台小游戏，供本地学习用。画面、角色和关卡布局都是粉丝向实现，**不是任天堂授权产品**，请勿当作可上架或可公开分发的成品。

窗口大小 800×600，模拟固定 60 帧。两关：`1-1` → `1-2`。

## 环境与运行

需要 Python 3.10+（本仓库在 3.12 下验证过）。

```bash
cd /path/to/Mario
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run_game.py
```


## 操作

| 按键 | 作用 |
|------|------|
| `←` `→` | 左右移动 |
| `A` | 跳跃；标题画面也可开局 |
| `S` | 加速跑；火焰马里奥时发射火球；标题画面也可开局 |
| `↓` | 大马里奥下蹲 |
| `Enter` | 标题画面开始游戏 |
| `F5` | 窗口标题显示 / 隐藏帧率 |
| 关窗口 | 退出 |


关卡数据在 `data/levels/` 的 JSON 里。新增一关：复制一份 JSON、改 `id` / `next_level`，并让上一关的 `next_level` 指向它即可，启动时会自动扫描。

## 测试

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m unittest tests.test_levels tests.test_runtime
```

无显示器的环境必须设置上面两个 `dummy` 变量。

## 打包成可执行文件

推荐 **目录包（onedir）**：Pygame 要带图、音、关卡 JSON，单文件包启动会更慢，也更难排查缺资源。

1. 安装打包工具（不必写进游戏运行依赖）：

   ```bash
   source venv/bin/activate
   pip install pyinstaller
   ```

2. 在仓库根目录执行：

   ```bash
   pyinstaller mario.spec
   ```

3. 产物在 `dist/Mario/`：

   - macOS / Linux：运行 `dist/Mario/Mario`
   - Windows：运行 `dist/Mario/Mario.exe`

把整个 `dist/Mario` 文件夹一起拷走，不要只拷可执行文件。`resources/` 和 `data/levels/` 已打进包内。

### 常见问题

- **双击没反应**：临时把 `mario.spec` 里 `EXE(..., console=False)` 改成 `console=True` 再打一次，看控制台报错。
- **找不到图片或关卡**：确认是用仓库里的 `mario.spec` 打包，且命令是在项目根目录执行的。
- **macOS 提示已损坏 / 无法打开**：本机打的包一般可直接跑；拷到别的电脑可能被 Gatekeeper 拦截，需要在「系统设置 → 隐私与安全性」里允许，或在终端执行 `xattr -cr dist/Mario`。
- **Windows 杀毒误报**：PyInstaller 打包的程序偶尔会被标记，属于常见误报；用目录包、本机杀毒加白名单即可。

不建议把带任天堂风格素材的包上传到应用商店或公开网盘当「马里奥游戏」分发。

## 目录

```
run_game.py          入口
mario.spec           PyInstaller 配置
requirements.txt     运行依赖（pygame）
data/                游戏逻辑、关卡 JSON
resources/           图、音、字体
tests/               单元测试
```

## 许可

代码可作个人学习修改。`resources/` 中的图音为粉丝向素材，不包含任天堂授权；请勿用于商业发布。
