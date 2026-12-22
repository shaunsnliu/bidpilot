# 招标条款响应矩阵：MVP 验收约定

本目录包含合成材料、验收约定、离线校验器和 [DeerFlow Skill](skill/bid-compliance/SKILL.md)。真实模型端到端演示尚未验证。矩阵供人工复核，不是法律意见、资质认证或投标决定。

## 输入与输出

- 输入是两份 UTF-8 Markdown：[招标文件](fixtures/tender.md)和[能力说明](fixtures/capabilities.md)。演示约定：每条要求以独立的 `## REQ-001 标题` 形式标记，每条证据以独立的 `## EVD-001 标题` 形式标记；后三位是数字，ID 在各自文档内唯一。只支持这种显式标记，不从自由文本或扫描件推断条款。
- 输出为 `bid-compliance-matrix.md`，包含一张矩阵表。每个要求恰好一行，无额外要求；按输入顺序排列。原文位置使用 `tender.md#REQ-001` 这样的文档名加条款 ID，作为定位文本，不要求是可点击的 Markdown 锚点。
- 响应状态仅允许 `满足`、`不满足`、`待确认`。前两种必须引用一个现有证据 ID；`待确认` 表示所给材料不足，证据列填 `—`。不要把沉默解读成不满足，也不要把相似措辞当成满足。

## 合成样例的预期结果

| 条款 ID | 原文位置 | 响应状态 | 证据 ID |
| --- | --- | --- | --- |
| REQ-001 | tender.md#REQ-001 | 满足 | EVD-001 |
| REQ-002 | tender.md#REQ-002 | 不满足 | EVD-002 |
| REQ-003 | tender.md#REQ-003 | 待确认 | — |

## 运行离线校验

从仓库根目录运行，第三个参数替换成待审的矩阵路径：

```bash
python bid-compliance/validate_matrix.py bid-compliance/fixtures/tender.md bid-compliance/fixtures/capabilities.md path/to/bid-compliance-matrix.md
python -B -m unittest discover -s bid-compliance
```

校验器只接受上面约定的四列表格，不接受表格外正文或代码围栏；支持空白行和带 BOM 的 UTF-8。不需要连接 Gateway 或模型。通过返回 `0`，内容或读取错误返回 `1` 并在 stderr 提示首个问题，命令参数错误返回 `2`。

## 如何验收

1. **自动验收：** 对照输入核对 ID 集合、唯一性、顺序和原文位置；检查状态枚举及证据引用。坏例至少包含漏条款、重复条款、未知证据、位置错配、确定结论缺证据、空招标文件。能力说明没有证据时，允许输出全部 `待确认`。
2. **人工验收：** 对照原文判断证据是否支持状态。例如，把第一行的证据换成 `EVD-002`，ID 依然存在，但它只说明值班时段，不能证明到货时限。该错误需要人工判断；这份固定样例也可用上表的预期结果单独评分。
3. **集成演示：** 下载矩阵后，与上表逐条比对，并用离线校验器检查交付物。真实模型表现以实际演示与测试记录为准。

## 打包和演示

从仓库根目录运行仓库自带的打包工具。下面的 Git Bash 示例使用 Windows 上已准备好的后端虚拟环境（其中包含 PyYAML）和新建的临时目录，不向仓库写入安装包，也不改现有依赖。其他环境请使用已含 PyYAML 的 Python：

```bash
out_dir="$(mktemp -d)" && ./backend/.venv/Scripts/python.exe -B skills/public/skill-creator/scripts/package_skill.py bid-compliance/skill/bid-compliance "$out_dir"
```

1. 在已经运行的 DeerFlow 中打开 **Capability Center → Skills → Install .skill**，选择命令打印的 `bid-compliance.skill`。保留正常的安装检查；同名冲突时先确认现有 Skill，不覆盖。
2. 新建聊天，上传本目录的两份合成材料。发送 `/bid-compliance 请用两份上传材料生成招标条款响应矩阵`，并按实例策略处理文件工具审批。
3. 确认 **Skills used** 中可见 `bid-compliance`，并从产物面板下载 `bid-compliance-matrix.md`。如果 Skill 未激活、工具不可用或产物没有展示，记录具体失败点，不算演示通过。
4. 复跑离线校验，并检查三条状态及其证据是否与样例预期一致。可再用无证据的能力说明验证全部 `待确认`，或只上传一份材料验证请求补充、且不交付矩阵。

安装包只包含 Skill 说明；合成材料、参考答案和离线校验器不打包，分别由演示人员提供和运行。
