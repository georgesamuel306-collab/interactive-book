"""Command-line entry point.

    python -m engine all        # استخراج + فحص + تقرير
    python -m engine scan       # عرض الملفات المكتشفة فقط
    python -m engine extract    # استخراج النماذج والـ Manifest
    python -m engine validate   # فحص سلامة المحتوى
    python -m engine report     # إنشاء التقرير HTML
"""
import argparse
import sys

from . import pipeline
from .config import ROOT, Paths, load_settings
from .pipeline import PipelineError

COMMANDS = {
    "scan": "اكتشاف الملفات وحساب الـ Hash",
    "extract": "استخراج المحتوى وإنشاء النماذج",
    "validate": "فحص سلامة المحتوى مقارنةً بالأصل",
    "report": "إنشاء تقرير HTML",
    "all": "تشغيل كل المراحل",
    "design": "بناء الكتاب المصمم DOCX وPDF من المذكرات الناجحة فقط",
}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="engine", description="Educational Book Engine — Phase 1 (قراءة فقط)")
    parser.add_argument("--root", default=str(ROOT), help="مجلد المشروع")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)

    try:
        paths = Paths(args.root)
        settings = load_settings(paths.root)
    except FileNotFoundError as exc:
        print(f"ملف الإعدادات غير موجود: {exc}", file=sys.stderr)
        return 2

    try:
        if args.command == "scan":
            pipeline.cmd_scan(paths, settings)
            return 0
        if args.command == "extract":
            return 0 if pipeline.cmd_extract(paths, settings) is not None else 1
        if args.command == "validate":
            return 0 if pipeline.cmd_validate(paths, settings) else 1
        if args.command == "report":
            pipeline.cmd_report(paths, settings)
            return 0
        if args.command == "design":
            return 0 if pipeline.cmd_design(paths, settings) else 1
        if args.command == "all":
            return 0 if pipeline.cmd_all(paths, settings) else 1
    except PipelineError as exc:
        print(f"خطأ: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
