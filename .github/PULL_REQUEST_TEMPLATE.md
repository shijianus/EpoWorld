## 修改内容与原因

说明影响哪些版本、文档或工具。

## 验证

- [ ] `python tools/release.py check`
- [ ] `python -m unittest discover -s tests -v`
- [ ] 涉及原包时运行 `verify`，保持已有 ZIP 和标签不变
- [ ] 涉及图片时登记原图来源、尺寸与摘要并检查实际显示

## 交付影响

列出需要同步的 Release 说明／文档附件、已知限制与验证范围。
