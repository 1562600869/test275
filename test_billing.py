#!/usr/bin/env python3
from datetime import datetime, timedelta
import sys
sys.path.insert(0, '.')
from server import calculate_cost

print("=" * 60)
print("棋牌俱乐部计费系统测试")
print("=" * 60)
print(f"普通台费率: 20积分/分钟")
print(f"贵宾台费率: 50积分/分钟")
print(f"晚高峰(18:00-22:00)费率 × 1.5")
print("=" * 60)

def test_case(name, start_str, end_str, rate):
    print(f"\n测试: {name}")
    print(f"  开始: {start_str}")
    print(f"  结束: {end_str}")
    print(f"  基础费率: {rate}积分/分钟")
    
    cost = calculate_cost(rate, start_str, end_str)
    
    start = datetime.fromisoformat(start_str)
    end = datetime.fromisoformat(end_str)
    total_minutes = int((end - start).total_seconds() / 60)
    
    print(f"  时长: {total_minutes} 分钟")
    print(f"  计算费用: {cost} 积分")
    print(f"  平均费率: {cost/total_minutes:.1f} 积分/分钟" if total_minutes > 0 else "  时长太短")
    
    return cost

print("\n" + "=" * 60)
print("普通台测试 (20积分/分钟)")
print("=" * 60)

test_case("平峰时段 (10:00-10:30)", 
          "2026-05-16T10:00:00", 
          "2026-05-16T10:30:00", 20)

test_case("晚高峰时段 (19:00-19:30)", 
          "2026-05-16T19:00:00", 
          "2026-05-16T19:30:00", 20)

test_case("跨平峰到晚高峰 (17:45-18:15)", 
          "2026-05-16T17:45:00", 
          "2026-05-16T18:15:00", 20)

test_case("跨晚高峰到平峰 (21:45-22:15)", 
          "2026-05-16T21:45:00", 
          "2026-05-16T22:15:00", 20)

test_case("覆盖完整晚高峰 (17:00-23:00)", 
          "2026-05-16T17:00:00", 
          "2026-05-16T23:00:00", 20)

print("\n" + "=" * 60)
print("贵宾台测试 (50积分/分钟)")
print("=" * 60)

test_case("平峰时段 (10:00-10:30)", 
          "2026-05-16T10:00:00", 
          "2026-05-16T10:30:00", 50)

test_case("晚高峰时段 (19:00-19:30)", 
          "2026-05-16T19:00:00", 
          "2026-05-16T19:30:00", 50)

test_case("跨时段混合计费", 
          "2026-05-16T17:30:00", 
          "2026-05-16T22:30:00", 50)

print("\n" + "=" * 60)
print("验证计算: 跨平峰到晚高峰 (17:45-18:15)")
print("=" * 60)
print("17:45-18:00: 15分钟 × 20 = 300")
print("18:00-18:15: 15分钟 × 30 = 450")
print("总计: 750 积分")

print("\n" + "=" * 60)
print("测试完成!")
print("=" * 60)
