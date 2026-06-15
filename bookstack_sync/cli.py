import sys
import argparse

from bookstack_sync.config import load_config
from bookstack_sync.sync import SyncEngine


def main():
    parser = argparse.ArgumentParser(
        description="BookStack API 数据同步模块 - 拉取内容并切分为向量化片段"
    )
    parser.add_argument(
        "-c", "--config",
        default=None,
        help="配置文件路径（默认: bookstack_config.toml / bookstack_config.yaml）"
    )
    parser.add_argument(
        "-m", "--mode",
        choices=["full", "incremental"],
        default=None,
        help="同步模式: full（全量）或 incremental（增量，默认）"
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="输出 JSON 文件路径（默认输出到 stdout）"
    )

    args = parser.parse_args()

    try:
        config = load_config(args.config)
    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        print("请创建配置文件，参考示例: bookstack_config.toml.example", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"配置加载失败: {e}", file=sys.stderr)
        sys.exit(1)

    if args.mode:
        config.sync.mode = args.mode

    engine = SyncEngine(config)

    try:
        if config.sync.mode == "full":
            print("开始全量同步...", file=sys.stderr)
            chunks = engine.run_full()
        else:
            print("开始增量同步...", file=sys.stderr)
            chunks = engine.run_incremental()

        print(f"同步完成，共 {len(chunks)} 个 chunk", file=sys.stderr)

        json_output = engine.export_json(chunks, args.output)
        if not args.output:
            print(json_output)

    except Exception as e:
        print(f"同步失败: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
