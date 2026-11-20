把新版 CppCoreGuidelines.md 放到仓库根目录，然后直接对 Codex 说：

> 根据新版 CppCoreGuidelines.md 更新 cpp-core-guidelines-review skill。按章节核对新增、修改和删除的规则，更新审查清单和规则编号。保持项目规范优先，C++ Core Guidelines 只补充项目未规定的事项。更新后验证章节覆盖和规则引用，并列出会影响审查结论的变化。

通常更新的是 references/checklist.md 里的审查清单。只有审查流程需要调整时，才改 SKILL.md。如果手头有旧版文档或对应的 Git 提交，一并提供，Codex 就能按差异更新。 章节清单 (.agents/skills/cpp-core-guidelines-review/references/checklist.md)