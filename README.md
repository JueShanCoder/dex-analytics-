# Zora Creator Token 狙击手分析工具

一个用于分析 Zora Creator Token 狙击手地址交易行为的 Python 工具，帮助理解早期进场者的交易模式，为交易决策提供数据支持。

## 功能特性

### 核心功能
- **狙击手交易分析**：分析指定地址在 Zora Creator Token 中的早期交易行为
- **社交数据整合**：获取代币创作者的多平台社交媒体数据（Twitter、Farcaster、Instagram、TikTok）
- **退出检测**：智能检测狙击手是否已完全退出（卖出95%以上代币）
- **市值计算**：基于 Zora 经济模型（5亿流通量）准确计算市值
- **策略建议**：根据历史数据提供买入金额建议和预期收益分析

### 数据来源
- **Codex API**：获取链上交易数据
- **Zora Profile API**：获取创作者社交账号和验证状态
- **Wallchain API**：获取 Twitter 评分数据

## 安装

```bash
# 克隆仓库
git clone <repository-url>
cd dex-analytics-

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

### 命令行使用

```bash
# 分析单个地址
python -m src.main 0x1234567890abcdef...

# 分析多个地址
python -m src.main 0xaddr1... 0xaddr2... 0xaddr3...

# 从文件读取地址列表
python -m src.main addresses.txt
```

### 输入格式

支持三种输入方式：
1. **命令行参数**：直接传入一个或多个地址
2. **文本文件**：每行一个地址
3. **逗号分隔**：地址之间用逗号分隔

## 输出文件

分析完成后会在 `outputs/` 目录生成以下文件：

### 1. Token 交易明细文件
- **文件名格式**：`{token_symbol}_{token_address}[_EXITED].csv`
- **内容**：该 Token 的前20笔买入交易详细信息

#### 主要字段说明：

**基础交易信息**：
- `position` - 交易位置（1-20）
- `tradeType` - 交易类型（buy/sell）
- `maker` - 交易者地址
- `priceUsd` - 每个代币的价格
- `amountNonLiquidityToken` - 交易的代币数量
- `priceUsdTotal` - 交易总金额（USD）

**市值和流通量**：
- `circulatingSupply` - 流通量（固定5亿）
- `marketCap` - 市值（价格 × 5亿）

**流动性指标**：
- `cumulativeLiquidity` - **累积流动性（LP费用）**
  - 计算：每笔交易金额 × 0.2% LP费，然后累加
  - 意义：从第1笔到当前，LP提供者累计赚取的费用
  - 示例：如果累计交易$100,000，则累积流动性 = $200

- `liquidityRatio` - **流动性比率**
  - 计算：累积流动性 ÷ 市值 × 100%
  - 意义：LP费用相对于市值的占比
  - 示例：0.01% 表示LP费用占市值的万分之一
  - 用途：比率越高，说明相对于市值，交易越活跃

**如何解读这些流动性指标**：

1. **累积流动性增长快** → 交易量大，市场活跃
2. **流动性比率高** → 相对于市值，换手率高
3. **早期流动性低** → 可能是新项目，交易刚开始
4. **流动性突然增加** → 可能有大额交易或市场关注度提升

### 2. 交易策略汇总文件
- **文件名**：`trading_strategy_summary.csv`
- **内容**：所有分析代币的策略汇总
- **用途**：快速评估哪些代币值得关注，以及应该采用什么样的交易策略

## 字段详细说明

### Token 基础信息
| 字段名 | 含义 | 示例 |
|--------|------|------|
| `token_symbol` | 代币符号 | `mystnixy` |
| `token_address` | 代币合约地址 | `0x1234...abcd` |

### 狙击手分析
| 字段名 | 含义 | 示例 | 解读 |
|--------|------|------|------|
| `sniper_position` | 狙击手进场位置 | `3` | 表示狙击手是第3个买入的，越小越早 |
| `sniper_buy_usd` | 狙击手买入金额 | `$412.58` | 狙击手实际投入的美元金额 |
| `sniper_exit_status` | 退出状态 | `已退出`/`仍持有` | 判断狙击手是否已卖出（>95%） |
| `position_quality` | 位置质量评估 | `优秀`/`良好`/`一般` | 1-5位:优秀, 6-10位:良好, 11+位:一般 |

### 社交媒体影响力
| 字段名 | 含义 | 示例 | 重要性 |
|--------|------|------|---------|
| `is_verified_creator` | 是否认证创作者 | `是`/`否` | 认证创作者的代币通常更可靠 |
| `twitter_username` | Twitter用户名 | `@creator` | 用于查看创作者社交活跃度 |
| `twitter_followers` | Twitter粉丝数 | `5000` | 粉丝越多，传播能力越强 |
| `twitter_score` | Wallchain评分 | `85` | 综合评估Twitter影响力（0-100） |
| `farcaster_username` | Farcaster用户名 | `creator.eth` | Web3社交平台账号 |
| `farcaster_followers` | Farcaster粉丝数 | `1200` | Farcaster平台影响力 |
| `instagram_username` | Instagram用户名 | `creator_ig` | 视觉内容平台账号 |
| `instagram_followers` | Instagram粉丝数 | `10000` | Instagram影响力 |
| `tiktok_username` | TikTok用户名 | `creator_tt` | 短视频平台账号 |
| `tiktok_followers` | TikTok粉丝数 | `50000` | TikTok影响力 |
| `total_followers` | 总粉丝数 | `66200` | 所有平台粉丝总和 |

### 买入行为分析
| 字段名 | 含义 | 示例 | 用途 |
|--------|------|------|------|
| `avg_buy_1-5` | 前5位平均买入 | `$412.58` | 了解最早期投资者的投入规模 |
| `avg_buy_6-10` | 6-10位平均买入 | `$205.87` | 早期跟随者的投入规模 |
| `avg_buy_11-15` | 11-15位平均买入 | `$308.32` | 中期进场者的投入规模 |
| `avg_buy_16-20` | 16-20位平均买入 | `$514.29` | 后期进场者的投入规模 |

### 价格和市值变化趋势
| 字段名 | 含义 | 示例 | 解读方法 |
|--------|------|------|----------|
| `price_changes_1-20` | 20个位置的价格变化 | `0.0%,5.2%,10.3%,...,50.1%` | 逗号分隔的20个百分比，显示价格上涨趋势 |
| `mc_changes_1-20` | 20个位置的市值变化 | `0.0%,5.2%,10.3%,...,50.1%` | 逗号分隔的20个百分比，显示市值增长趋势 |

**关于市值计算**：
- 市值 = 价格 × 5亿（固定流通量）
- Zora Creator Token 采用固定供应量模型，不是动态铸造
- 因此 `mc_changes` 和 `price_changes` 的百分比必然相同
- 保留两个字段是为了概念完整性和与其他代币分析工具保持一致

**解读方法**：
- 关注价格变化趋势：稳定上升 vs 剧烈波动
- 早期快速上涨（如前5位涨幅>100%）通常表示项目热度高
- 后期涨幅放缓可能表示进入稳定期或接近顶部

### 交易统计
| 字段名 | 含义 | 示例 | 意义 |
|--------|------|------|------|
| `total_buy_trades` | 总买入交易数 | `20` | 前20笔买入交易的数量 |
| `total_sell_trades` | 总卖出交易数 | `5` | 期间发生的卖出交易数 |

### 策略建议
| 字段名 | 含义 | 计算方法 | 使用建议 |
|--------|------|----------|----------|
| `median_buy_amount` | 中位数买入金额 | `$275.43` | 前10笔交易的中位数，代表典型投资额 |
| `suggested_buy_amount` | 建议买入金额 | `$413.15` | 中位数×1.5，适度激进的投资建议 |
| `expected_profit_if_top5` | 预期收益率 | `231.2%` | 如果你能进入前5位，到第10位时的预期涨幅 |

### 如何使用这些数据做决策

#### 1. 筛选优质标的
- 查看 `position_quality` = `优秀` 的代币
- 关注 `is_verified_creator` = `是` 的项目
- 选择 `total_followers` > 10000 的创作者

#### 2. 判断进场时机
- 如果 `sniper_exit_status` = `已退出`，说明早期投资者已离场
- 查看 `price_changes_1-20`，如果后期涨幅放缓，可能已错过最佳时机
- 如果涨幅稳定上升，仍有机会

#### 3. 确定投资金额
- 参考 `suggested_buy_amount` 作为基准
- 根据自己的风险承受能力调整（保守×0.5，激进×2）
- 观察 `avg_buy_1-5` 了解"聪明钱"的投入规模

#### 4. 评估潜在收益
- `expected_profit_if_top5` 显示理想情况下的收益
- 结合 `mc_changes_1-20` 评估增长潜力
- 社交媒体粉丝数越多，传播潜力越大

## Zora Creator Token 经济模型

- **总供应量**：10亿枚（固定）
- **流通量**：5亿枚（固定，可在市场交易）
- **非流通量**：5亿枚（锁定/预留）
- **LP手续费**：0.2%（每笔交易）
- **交易机制**：AMM（自动做市商）池

## 项目结构

```
dex-analytics-/
├── src/
│   ├── main.py              # 主程序入口
│   ├── analyzers/
│   │   └── sniper_analyzer.py   # 狙击手分析逻辑
│   ├── apis/
│   │   ├── codex_api.py        # Codex API 客户端
│   │   ├── zora_api.py         # Zora Profile API
│   │   └── wallchain_api.py    # Wallchain API
│   └── utils/
│       └── reporter.py         # 报告生成器
├── outputs/                 # 输出文件目录
├── requirements.txt         # 项目依赖
└── README.md               # 本文档
```

## 技术特点

1. **顺序处理**：为避免 API 限流，采用顺序处理而非并发
2. **连接池优化**：使用 HTTP Session 池提高性能
3. **智能退出检测**：当狙击手卖出95%以上代币时标记为已退出
4. **动态字段**：社交媒体字段仅在有数据时才添加到 CSV
5. **中文本地化**：所有输出信息均为中文

## 注意事项

- 请求频率限制：每个请求间隔 300ms，避免 API 限流
- 数据准确性：市值计算基于 5亿流通量，符合 Zora 经济模型
- 退出检测：卖出量达到买入量的 95% 即认定为完全退出

## 依赖项

主要依赖：
- `requests` - HTTP 请求
- `pandas` - 数据处理
- `colorama` - 终端彩色输出
- `tabulate` - 表格格式化

## License

[待定]

## 贡献

欢迎提交 Issue 和 Pull Request！