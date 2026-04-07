# 文档目录

本目录按版本归档组织，结构如下：

```
docs/
├── v0.1/                           # v0.1 版本文档（已归档）
│   ├── requirements.md            # 需求规格说明书
│   ├── design.md                  # 详细设计文档
│   └── weather_records_backup_v0.1.sql  # 数据备份
│
├── v0.2/                           # v0.2 版本文档
│   ├── refactor-v0.2.md           # 重构计划
│   └── 2026-04-07-prediction-matrix.md  # 预测矩阵功能需求
│
├── current/                        # 当前有效文档
│   ├── operations.md              # 运维操作指南
│   ├── database-operations.md     # 数据库操作指南
│   └── qweather-api.md            # 和风天气 API 文档
│
├── mockups/                        # UI 原型
│   ├── city-detail-mockup.html    # 城市详情页原型
│   ├── city-detail-v0.2-mockup.html
│   └── dashboard-mockup.html      # 仪表盘原型
│
└── development-log/                # 开发日志
    └── 2026-04-05.md
```

## 版本说明

- **v0.1**: 初始版本，基础天气数据采集和展示
- **v0.2**: 增加预测历史追踪和 3 天数据采集功能

## 文档命名规范

- 版本目录下的功能需求文档使用日期前缀：`YYYY-MM-DD-feature-name.md`
- 归档文档保持原名称
- 新文档统一放在对应版本目录下