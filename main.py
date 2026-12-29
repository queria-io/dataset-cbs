"""CBS の統計と境界を取得して年次表を作ります。"""
from dbt.cli.main import dbtRunner

from pipelines.areas import fetch
from pipelines import statline


def main():
    fetch()
    statline.fetch()
    runner = dbtRunner()
    for args in (["deps"], ["build"], ["docs", "generate"]):
        if not runner.invoke(args).success:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
