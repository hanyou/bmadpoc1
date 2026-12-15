# 工单状态流转判定表

本文件由 `python3 ticket_transition_validator.py matrix` 生成（128 种组合：8 个原状态 × 8 个新状态 × 2 种操作者），判定来自校验器自身的规则，需人工对照史诗 `epic-ticket-transition-validator/epic-ticket-transition-validator.md` 逐格核对；规则变更后请重新生成，不要手工编辑。

| 原状态 | 新状态 | 操作者 | 判定 | 违反规则 | 原因 |
| --- | --- | --- | --- | --- | --- |
| draft | draft | human | 不合法 | REQ-06 | 'draft' → 'draft' 不在合法流转清单 |
| draft | draft | agent | 不合法 | REQ-06 | 'draft' → 'draft' 不在合法流转清单 |
| draft | ready-for-dev | human | 合法 |  |  |
| draft | ready-for-dev | agent | 合法 |  |  |
| draft | in-progress | human | 不合法 | REQ-06 | 'draft' → 'in-progress' 不在合法流转清单 |
| draft | in-progress | agent | 不合法 | REQ-06 | 'draft' → 'in-progress' 不在合法流转清单 |
| draft | in-review | human | 不合法 | REQ-06 | 'draft' → 'in-review' 不在合法流转清单 |
| draft | in-review | agent | 不合法 | REQ-06 | 'draft' → 'in-review' 不在合法流转清单 |
| draft | built | human | 不合法 | REQ-06 | 'draft' → 'built' 不在合法流转清单 |
| draft | built | agent | 不合法 | REQ-06 | 'draft' → 'built' 不在合法流转清单 |
| draft | done | human | 不合法 | REQ-06 | 'draft' → 'done' 不在合法流转清单 |
| draft | done | agent | 不合法 | REQ-06 | 'draft' → 'done' 不在合法流转清单 |
| draft | blocked | human | 不合法 | REQ-06 | 'draft' → 'blocked' 不在合法流转清单 |
| draft | blocked | agent | 不合法 | REQ-06 | 'draft' → 'blocked' 不在合法流转清单 |
| draft | dropped | human | 合法 |  |  |
| draft | dropped | agent | 合法 |  |  |
| ready-for-dev | draft | human | 不合法 | REQ-06 | 'ready-for-dev' → 'draft' 不在合法流转清单 |
| ready-for-dev | draft | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'draft' 不在合法流转清单 |
| ready-for-dev | ready-for-dev | human | 不合法 | REQ-06 | 'ready-for-dev' → 'ready-for-dev' 不在合法流转清单 |
| ready-for-dev | ready-for-dev | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'ready-for-dev' 不在合法流转清单 |
| ready-for-dev | in-progress | human | 合法 |  |  |
| ready-for-dev | in-progress | agent | 合法 |  |  |
| ready-for-dev | in-review | human | 不合法 | REQ-06 | 'ready-for-dev' → 'in-review' 不在合法流转清单 |
| ready-for-dev | in-review | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'in-review' 不在合法流转清单 |
| ready-for-dev | built | human | 不合法 | REQ-06 | 'ready-for-dev' → 'built' 不在合法流转清单 |
| ready-for-dev | built | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'built' 不在合法流转清单 |
| ready-for-dev | done | human | 不合法 | REQ-06 | 'ready-for-dev' → 'done' 不在合法流转清单 |
| ready-for-dev | done | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'done' 不在合法流转清单 |
| ready-for-dev | blocked | human | 不合法 | REQ-06 | 'ready-for-dev' → 'blocked' 不在合法流转清单 |
| ready-for-dev | blocked | agent | 不合法 | REQ-06 | 'ready-for-dev' → 'blocked' 不在合法流转清单 |
| ready-for-dev | dropped | human | 合法 |  |  |
| ready-for-dev | dropped | agent | 合法 |  |  |
| in-progress | draft | human | 不合法 | REQ-06 | 'in-progress' → 'draft' 不在合法流转清单 |
| in-progress | draft | agent | 不合法 | REQ-06 | 'in-progress' → 'draft' 不在合法流转清单 |
| in-progress | ready-for-dev | human | 不合法 | REQ-06 | 'in-progress' → 'ready-for-dev' 不在合法流转清单 |
| in-progress | ready-for-dev | agent | 不合法 | REQ-06 | 'in-progress' → 'ready-for-dev' 不在合法流转清单 |
| in-progress | in-progress | human | 不合法 | REQ-06 | 'in-progress' → 'in-progress' 不在合法流转清单 |
| in-progress | in-progress | agent | 不合法 | REQ-06 | 'in-progress' → 'in-progress' 不在合法流转清单 |
| in-progress | in-review | human | 合法 |  |  |
| in-progress | in-review | agent | 合法 |  |  |
| in-progress | built | human | 不合法 | REQ-06 | 'in-progress' → 'built' 不在合法流转清单 |
| in-progress | built | agent | 不合法 | REQ-06 | 'in-progress' → 'built' 不在合法流转清单 |
| in-progress | done | human | 不合法 | REQ-06 | 'in-progress' → 'done' 不在合法流转清单 |
| in-progress | done | agent | 不合法 | REQ-06 | 'in-progress' → 'done' 不在合法流转清单 |
| in-progress | blocked | human | 合法 |  |  |
| in-progress | blocked | agent | 合法 |  |  |
| in-progress | dropped | human | 合法 |  |  |
| in-progress | dropped | agent | 合法 |  |  |
| in-review | draft | human | 不合法 | REQ-06 | 'in-review' → 'draft' 不在合法流转清单 |
| in-review | draft | agent | 不合法 | REQ-06 | 'in-review' → 'draft' 不在合法流转清单 |
| in-review | ready-for-dev | human | 不合法 | REQ-06 | 'in-review' → 'ready-for-dev' 不在合法流转清单 |
| in-review | ready-for-dev | agent | 不合法 | REQ-06 | 'in-review' → 'ready-for-dev' 不在合法流转清单 |
| in-review | in-progress | human | 不合法 | REQ-06 | 'in-review' → 'in-progress' 不在合法流转清单 |
| in-review | in-progress | agent | 不合法 | REQ-06 | 'in-review' → 'in-progress' 不在合法流转清单 |
| in-review | in-review | human | 不合法 | REQ-06 | 'in-review' → 'in-review' 不在合法流转清单 |
| in-review | in-review | agent | 不合法 | REQ-06 | 'in-review' → 'in-review' 不在合法流转清单 |
| in-review | built | human | 合法 |  |  |
| in-review | built | agent | 合法 |  |  |
| in-review | done | human | 不合法 | REQ-06 | 'in-review' → 'done' 不在合法流转清单 |
| in-review | done | agent | 不合法 | REQ-06 | 'in-review' → 'done' 不在合法流转清单 |
| in-review | blocked | human | 不合法 | REQ-06 | 'in-review' → 'blocked' 不在合法流转清单 |
| in-review | blocked | agent | 不合法 | REQ-06 | 'in-review' → 'blocked' 不在合法流转清单 |
| in-review | dropped | human | 合法 |  |  |
| in-review | dropped | agent | 合法 |  |  |
| built | draft | human | 不合法 | REQ-06 | 'built' → 'draft' 不在合法流转清单 |
| built | draft | agent | 不合法 | REQ-06 | 'built' → 'draft' 不在合法流转清单 |
| built | ready-for-dev | human | 不合法 | REQ-06 | 'built' → 'ready-for-dev' 不在合法流转清单 |
| built | ready-for-dev | agent | 不合法 | REQ-06 | 'built' → 'ready-for-dev' 不在合法流转清单 |
| built | in-progress | human | 不合法 | REQ-06 | 'built' → 'in-progress' 不在合法流转清单 |
| built | in-progress | agent | 不合法 | REQ-06 | 'built' → 'in-progress' 不在合法流转清单 |
| built | in-review | human | 不合法 | REQ-06 | 'built' → 'in-review' 不在合法流转清单 |
| built | in-review | agent | 不合法 | REQ-06 | 'built' → 'in-review' 不在合法流转清单 |
| built | built | human | 不合法 | REQ-06 | 'built' → 'built' 不在合法流转清单 |
| built | built | agent | 不合法 | REQ-06 | 'built' → 'built' 不在合法流转清单 |
| built | done | human | 合法 |  |  |
| built | done | agent | 不合法 | REQ-07 | done 只能由人标记 |
| built | blocked | human | 不合法 | REQ-06 | 'built' → 'blocked' 不在合法流转清单 |
| built | blocked | agent | 不合法 | REQ-06 | 'built' → 'blocked' 不在合法流转清单 |
| built | dropped | human | 合法 |  |  |
| built | dropped | agent | 合法 |  |  |
| done | draft | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | draft | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | ready-for-dev | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | ready-for-dev | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | in-progress | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | in-progress | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | in-review | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | in-review | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | built | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | built | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | done | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | done | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | blocked | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | blocked | agent | 不合法 | REQ-05 | 终态不能再流转 |
| done | dropped | human | 不合法 | REQ-05 | 终态不能再流转 |
| done | dropped | agent | 不合法 | REQ-05 | 终态不能再流转 |
| blocked | draft | human | 不合法 | REQ-06 | 'blocked' → 'draft' 不在合法流转清单 |
| blocked | draft | agent | 不合法 | REQ-06 | 'blocked' → 'draft' 不在合法流转清单 |
| blocked | ready-for-dev | human | 不合法 | REQ-06 | 'blocked' → 'ready-for-dev' 不在合法流转清单 |
| blocked | ready-for-dev | agent | 不合法 | REQ-06 | 'blocked' → 'ready-for-dev' 不在合法流转清单 |
| blocked | in-progress | human | 合法 |  |  |
| blocked | in-progress | agent | 合法 |  |  |
| blocked | in-review | human | 不合法 | REQ-06 | 'blocked' → 'in-review' 不在合法流转清单 |
| blocked | in-review | agent | 不合法 | REQ-06 | 'blocked' → 'in-review' 不在合法流转清单 |
| blocked | built | human | 不合法 | REQ-06 | 'blocked' → 'built' 不在合法流转清单 |
| blocked | built | agent | 不合法 | REQ-06 | 'blocked' → 'built' 不在合法流转清单 |
| blocked | done | human | 不合法 | REQ-06 | 'blocked' → 'done' 不在合法流转清单 |
| blocked | done | agent | 不合法 | REQ-06 | 'blocked' → 'done' 不在合法流转清单 |
| blocked | blocked | human | 不合法 | REQ-06 | 'blocked' → 'blocked' 不在合法流转清单 |
| blocked | blocked | agent | 不合法 | REQ-06 | 'blocked' → 'blocked' 不在合法流转清单 |
| blocked | dropped | human | 合法 |  |  |
| blocked | dropped | agent | 合法 |  |  |
| dropped | draft | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | draft | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | ready-for-dev | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | ready-for-dev | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | in-progress | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | in-progress | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | in-review | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | in-review | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | built | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | built | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | done | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | done | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | blocked | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | blocked | agent | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | dropped | human | 不合法 | REQ-05 | 终态不能再流转 |
| dropped | dropped | agent | 不合法 | REQ-05 | 终态不能再流转 |
