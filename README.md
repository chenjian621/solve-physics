# solve-physics

面向中国初中、高中物理题的中文详解 Skill。

## 使用

在 Codex 中输入 `$solve-physics`，然后粘贴题干或附上题图。

它会先核对题目条件、研究对象、图像和单位，再说明建模依据、列式过程、结果和独立复核。条件不足、图像不清或参考答案与题设冲突时，会明确指出可确定的部分。

## 包含内容

- `SKILL.md` 技能主流程
- `references/` 模型、读图实验和详解示范
- `scripts/check_units.py` 物理算式单位与数值复核工具
- `agents/openai.yaml` Codex 界面元数据

## 安装

将此目录复制到用户技能目录 `~/.codex/skills/solve-physics`，或把整个仓库交给支持 Codex Skills 的环境加载。

## 说明

本 Skill 经过一组自编初高中题和单位测试验证。测试能提升可靠性，但无法证明任意新题都绝对正确。正式考试、教材版本和评分标准应以题目原件及当地要求为准。
