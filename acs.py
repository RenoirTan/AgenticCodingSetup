#!/usr/bin/env python3

import logging
import os
import shlex
import sys
from argparse import ArgumentParser, Namespace, _SubParsersAction
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen
from typing import TYPE_CHECKING, Any, ClassVar, Literal, Self

import yaml

if TYPE_CHECKING:
    from _typeshed import SupportsWrite


def print_all_std(
    *values: object,
    sep: str | None = " ",
    end: str | None = "\n",
    file: SupportsWrite[str] | None = None,
    alt_file: SupportsWrite[str] | None = None,
    flush: Literal[False] = False,
):
    def p(file):
        print(*values, sep=sep, end=end, file=file, flush=flush)

    p(file)
    if not sys.stdout.isatty():
        p(alt_file or sys.stderr)


@dataclass
class AcsDirLink:
    src: str
    dest: str
    opts: Literal["ro", "rw"] = field(default="rw")

    @property
    def src_path(self) -> Path:
        return Path(self.src)

    @property
    def dest_path(self) -> Path:
        return Path(self.dest)

    @classmethod
    def parse_dir(cls, dir: str):
        components = dir.split(":")
        n = len(components)
        if n == 1:
            return {"src": components[0], "dest": components[0]}
        elif n == 2:
            return {"src": components[0], "dest": components[1]}
        elif n == 3:
            return {
                "src": components[0],
                "dest": components[1],
                "opts": components[2],
            }
        else:
            raise ValueError(f"Invalid dir: {dir}")

    @classmethod
    def _from_dict(cls, d: dict[str, str]) -> AcsDirLink:
        return cls(**d)  # ty: ignore[invalid-argument-type]

    @classmethod
    def parse_dir_links(cls, dirs: Iterable[str]) -> list[AcsDirLink]:
        return [cls._from_dict(cls.parse_dir(d)) for d in dirs]

    def link(self, pretend: bool = False):
        src_path = self.src_path.absolute()
        dest_path = self.dest_path.absolute()
        if dest_path.exists():
            if dest_path.is_symlink() and src_path.resolve() == dest_path.resolve():
                logger.info(f"{src_path} already linked to {dest_path}")
                return
            else:
                raise FileExistsError(
                    f"{dest_path} already being used for something else"
                )
        else:
            logger.info(f"Linking {dest_path} to {src_path}")
            if not pretend:
                dest_path.symlink_to(src_path)

    def unlink(self, pretend: bool = False, remove_broken: bool = False):
        src_path = self.src_path.absolute()
        dest_path = self.dest_path.absolute()
        if dest_path.exists() or (remove_broken and dest_path.is_symlink()):
            if dest_path.is_symlink() and src_path.resolve() == dest_path.resolve():
                logger.info(f"Unlinking {dest_path}")
                if not pretend:
                    dest_path.unlink(missing_ok=True)
            else:
                raise FileExistsError(f"{dest_path} being used for something else")
        else:
            logger.warning(f"{dest_path} is missing, skipping unlink")

    def as_mount_str(self, default_opt: str = "rw") -> str:
        opts = "" if self.opts == default_opt else f":{self.opts}"
        return f"{shlex.quote(str(self.src_path))}:{shlex.quote(str(self.dest_path))}{opts}"

    def as_msb_mount_str(self) -> str:
        return self.as_mount_str("rw")


ORIG_PWD = Path.cwd()
REPO_ROOT = Path(__file__).parent.absolute()
LOGS_DIR = REPO_ROOT / "log"
UNIVERSAL_DIR = REPO_ROOT / "universal"
UNIVERSAL_CONFIG_DIR = UNIVERSAL_DIR / "config" / "v2" / ".agents"
OPENCODE_DIR = REPO_ROOT / "opencode"
OPENCODE_CONFIG_DIR = OPENCODE_DIR / "config" / "v2" / "opencode"

UNIVERSAL_CONFIG_SRC = Path(UNIVERSAL_CONFIG_DIR)
UNIVERSAL_CONFIG_DEST = Path("/home/agent/.agents")
UNIVERSAL_CONFIG_LINK = AcsDirLink(
    src=str(UNIVERSAL_CONFIG_SRC),
    dest=str(UNIVERSAL_CONFIG_DEST),
)

SBX3_UNIVERSAL_DIR = UNIVERSAL_DIR / "sbx3"
SBX3_UNIVERSAL_KITS_DIR = SBX3_UNIVERSAL_DIR / "kits"
SBX3_UNIVERSAL_BUILD_ARGS = SBX3_UNIVERSAL_DIR / "build-args.sbx3.yaml"
SBX3_COREMIXIN_DIR = SBX3_UNIVERSAL_KITS_DIR / "core-mixin"
SBX3_COREMIXIN_YAML = SBX3_COREMIXIN_DIR / "core-mixin.yaml"
SBX3_DDGSMIXIN_DIR = SBX3_UNIVERSAL_KITS_DIR / "ddgs-mixin"
SBX3_DDGSMIXIN_YAML = SBX3_DDGSMIXIN_DIR / "ddgs-mixin.yaml"

SBX_OPENCODE_CONFIG_SRC = OPENCODE_CONFIG_DIR
SBX_OPENCODE_CONFIG_DEST = Path("/home/agent/sandbox/opencode/config")
# SBX_OPENCODE_CONFIG_DEST = Path("/home/agent/.config/opencode")
SBX_OPENCODE_CONFIG_LINK = AcsDirLink(
    src=str(SBX_OPENCODE_CONFIG_SRC),
    dest=str(SBX_OPENCODE_CONFIG_DEST),
)

SBXOLD_OPENCODE_DIR = OPENCODE_DIR / "sbxold"
SBXOLD_OPENCODE_KITS_DIR = SBXOLD_OPENCODE_DIR / "kits"
# SBXOLD_OPENCODE_CONFIGS_DIR = SBX_OPENCODE_DIR / "config" / "v2"
SBXOLD_OPENCODE_KIT_SRC = SBXOLD_OPENCODE_KITS_DIR / "opencode-kit-v2"
SBXOLD_OPENCODE_KIT_DEST = Path("/home/agent/sandbox/opencode/kit")
SBXOLD_OPENCODE_KIT_LINK = AcsDirLink(
    src=str(SBXOLD_OPENCODE_KIT_SRC),
    dest=str(SBXOLD_OPENCODE_KIT_DEST),
)
SBXOLD_OPENCODE_BUILD_ARGS = SBXOLD_OPENCODE_DIR / "build-args.sbxoc.yaml"
SBXOLD_OPENCODE_COMPOSE = SBXOLD_OPENCODE_DIR / "docker-compose.sbxoc.yaml"
SBXOLD_OPENCODE_BUILD_ENV = SBXOLD_OPENCODE_DIR / ".env"
SBXOLD_OPENCODE_TEMPLATES_DIR = SBXOLD_OPENCODE_DIR / "templates"
SBXOLD_OPENCODE_COMMON_LINKS = [
    SBXOLD_OPENCODE_KIT_LINK,
    SBX_OPENCODE_CONFIG_LINK,
    UNIVERSAL_CONFIG_LINK,
]

SBX3_OPENCODE_DIR = OPENCODE_DIR / "sbx3"
SBX3_OPENCODE_KITS_DIR = SBX3_OPENCODE_DIR / "kits"
SBX3_OPENCODE_SET_DIR = SBX3_OPENCODE_KITS_DIR / "sbx3oc-set"
SBX3_OPENCODE_SET_YAML = SBX3_OPENCODE_SET_DIR / "sbx3oc-set.yaml"
SBX3_OPENCODE_BUILD_ARGS = SBX3_OPENCODE_DIR / "build-args.sbx3oc.yaml"
SBX3_OPENCODE_COMMON_LINKS = [
    SBX_OPENCODE_CONFIG_LINK,
    UNIVERSAL_CONFIG_LINK,
]

MSB_OPENCODE_DIR = OPENCODE_DIR / "msb"
MSB_OPENCODE_COMPOSE = MSB_OPENCODE_DIR / "docker-compose.msboc.yaml"
MSB_OPENCODE_BUILD_ARGS = MSB_OPENCODE_DIR / "build-args.msboc.yaml"
MSB_OPENCODE_BUILD_ENV = MSB_OPENCODE_DIR / ".env"
MSB_OPENCODE_TEMPLATES_DIR = MSB_OPENCODE_DIR / "templates"
MSB_OPENCODE_CONFIG_SRC = OPENCODE_CONFIG_DIR


LOG_LEVEL: dict[str, int] = {
    "critical": logging.CRITICAL,
    "fatal": logging.FATAL,
    "error": logging.ERROR,
    "warning": logging.WARNING,
    "warn": logging.WARNING,
    "info": logging.INFO,
    "": logging.INFO,
    "debug": logging.DEBUG,
    "notset": logging.NOTSET,
}


def _resolve_log_level() -> int:
    raw = os.environ.get("ACS_LOG_LEVEL", "")
    if (level := LOG_LEVEL.get(raw.strip().lower())) is not None:
        return level
    print(f"Invalid log level: {raw}", file=sys.stderr)
    return logging.INFO


def _setup_logging() -> logging.Logger:
    logger = logging.getLogger(__name__)
    logger.setLevel(_resolve_log_level())
    log_formatter = logging.Formatter(
        "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_formatter)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        logger.warning("Could not make logs dir", exc_info=True)
    else:
        try:
            file_handler = logging.FileHandler(
                LOGS_DIR / f"{datetime.now(tz=UTC).isoformat()}.log"
            )
            file_handler.setFormatter(log_formatter)
            file_handler.setLevel(logging.DEBUG)
            logger.addHandler(file_handler)
        except Exception:
            logger.warning("Could not create log file", exc_info=True)

    return logger


logger = _setup_logging()


@dataclass
class BaseConfig:
    HELP: ClassVar[str] = ""
    NAME: ClassVar[str] = ""
    pretend: bool = field(default=False)

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {"pretend": namespace.pretend}

    @classmethod
    def from_namespace(cls, namespace: Namespace) -> Self:
        return cls(**cls.extract_namespace(namespace))

    @staticmethod
    def add_base_flags_to(parser: ArgumentParser) -> ArgumentParser:
        parser.add_argument(
            "-n",
            "--dry-run",
            "--pretend",
            dest="pretend",
            action="store_true",
            help="Perform a dry run",
        )
        return parser

    @classmethod
    def add_flags_to(cls, parser: ArgumentParser) -> ArgumentParser:
        return parser

    @classmethod
    def create_argparser(
        cls,
        *,
        subparsers: _SubParsersAction | None = None,
        prog: str | None = None,
        parents: Iterable[ArgumentParser] | None = None,
    ) -> ArgumentParser:
        name = prog or cls.NAME or None
        kwargs = {
            "description": cls.HELP or None,
            "parents": parents or [],
        }
        if subparsers is not None:
            kwargs["name"] = name
            return subparsers.add_parser(**kwargs)  # ty: ignore[invalid-argument-type]
        else:
            kwargs["prog"] = name
            return ArgumentParser(**kwargs)  # ty: ignore[invalid-argument-type]

    def to_action(self) -> BaseAction:
        return BaseAction(self)


@dataclass
class BaseBuildConfig(BaseConfig):
    NAME: ClassVar[str] = "build"
    HELP: ClassVar[str] = "Build images for agent harness."
    tag: str = field(default="")

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {
            **super().extract_namespace(namespace),
            "tag": namespace.tag,
        }

    @staticmethod
    def add_build_flags_to(parser: ArgumentParser) -> ArgumentParser:
        parser.add_argument(
            "-t",
            "--tag",
            dest="tag",
            default="",
            help="Image tag",
        )
        return parser

    def to_action(self) -> BaseBuildAction:
        return BaseBuildAction(self)


@dataclass
class _BasePreparatoryConfig(BaseConfig):
    dirs: list[str] = field(default_factory=list)

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {
            **super().extract_namespace(namespace),
            "dirs": namespace.dirs,
        }

    @staticmethod
    def add_preparatory_flags_to(parser: ArgumentParser) -> ArgumentParser:
        parser.add_argument(
            "-d",
            "--dir",
            dest="dirs",
            action="append",
            default=[],
            help="Additional directories to mount",
        )
        return parser


@dataclass
class BasePrepareConfig(_BasePreparatoryConfig):
    NAME: ClassVar[str] = "prepare"
    HELP: ClassVar[str] = "Prepare host for agent harness."
    tag: str = field(default="")

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {
            **super().extract_namespace(namespace),
            "tag": namespace.tag,
        }

    @staticmethod
    def add_prepare_flags_to(parser: ArgumentParser) -> ArgumentParser:
        parser = _BasePreparatoryConfig.add_preparatory_flags_to(parser)
        parser.add_argument(
            "-t",
            "--tag",
            dest="tag",
            default="",
            help="Image tag",
        )
        return parser

    def to_action(self) -> BasePrepareAction:
        return BasePrepareAction(self)


@dataclass
class BaseUnprepareConfig(_BasePreparatoryConfig):
    NAME: ClassVar[str] = "unprepare"
    HELP: ClassVar[str] = "Tear down setup for agent harness."

    @staticmethod
    def add_unprepare_flags_to(parser: ArgumentParser) -> ArgumentParser:
        return _BasePreparatoryConfig.add_preparatory_flags_to(parser)

    def to_action(self) -> BaseUnprepareAction:
        return BaseUnprepareAction(self)


@dataclass
class SbxocBuildConfig(BaseBuildConfig):
    NAME: ClassVar[str] = "sbxoc"
    HELP: ClassVar[str] = "Build OpenCode images for Docker Sandboxes."

    @classmethod
    def from_sbxoc_config(cls, config: SbxocBuildConfig) -> SbxocBuildConfig:
        return config

    def to_action(self) -> SbxocBuildAction:
        return Sbx3ocBuildConfig.from_sbxoc_config(self).to_action()


@dataclass
class SbxoldocBuildConfig(SbxocBuildConfig):
    NAME: ClassVar[str] = "sbxoldoc"
    HELP: ClassVar[str] = (
        "Build OpenCode images for Docker Sandboxes based on kits v1 or v2."
    )

    @classmethod
    def from_sbxoc_config(cls, config: SbxocBuildConfig) -> SbxoldocBuildConfig:
        return cls(**vars(config))

    def to_action(self) -> SbxoldocBuildAction:
        return SbxoldocBuildAction(self)


@dataclass
class Sbx3ocBuildConfig(SbxocBuildConfig):
    NAME: ClassVar[str] = "sbx3oc"
    HELP: ClassVar[str] = "Build OpenCode images for Docker Sandboxes based on kits v3."
    build_sbx3_universal: bool = field(default=False)

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {
            **super().extract_namespace(namespace),
            "build_sbx3_universal": namespace.build_sbx3_universal,
        }

    @classmethod
    def add_flags_to(cls, parser: ArgumentParser) -> ArgumentParser:
        parser = super().add_flags_to(parser)
        parser.add_argument(
            "--build-sbx3-universal",
            dest="build_sbx3_universal",
            action="store_true",
            help="Build the universal kits for Docker Sandboxes kits v3.",
        )
        return parser

    @classmethod
    def from_sbxoc_config(cls, config: SbxocBuildConfig) -> Sbx3ocBuildConfig:
        return cls(**vars(config), build_sbx3_universal=True)

    def to_action(self) -> Sbx3ocBuildAction:
        return Sbx3ocBuildAction(self)


@dataclass
class MsbocBuildConfig(BaseBuildConfig):
    NAME: ClassVar[str] = "msboc"
    HELP: ClassVar[str] = "Build OpenCode images for Microsandbox."

    def to_action(self) -> MsbocBuildAction:
        return MsbocBuildAction(self)


@dataclass
class SbxocPrepareConfig(BasePrepareConfig):
    NAME: ClassVar[str] = "sbxoc"
    HELP: ClassVar[str] = "Prepare host for an OpenCode agent on Docker Sandboxes."

    @classmethod
    def from_sbxoc_config(cls, config: SbxocPrepareConfig) -> SbxocPrepareConfig:
        return config

    def to_action(self) -> SbxocPrepareAction:
        return Sbx3ocPrepareConfig.from_sbxoc_config(self).to_action()


@dataclass
class SbxoldocPrepareConfig(SbxocPrepareConfig):
    NAME: ClassVar[str] = "sbxoldoc"
    HELP: ClassVar[str] = (
        "Prepare host for an OpenCode agent on Docker Sandboxes based on kits v1 or v2."
    )

    @classmethod
    def from_sbxoc_config(cls, config: SbxocPrepareConfig) -> SbxoldocPrepareConfig:
        return cls(**vars(config))

    def to_action(self) -> SbxoldocPrepareAction:
        return SbxoldocPrepareAction(self)


@dataclass
class Sbx3ocPrepareConfig(SbxocPrepareConfig):
    NAME: ClassVar[str] = "sbx3oc"
    HELP: ClassVar[str] = (
        "Prepare host for an OpenCode agent on Docker Sandboxes based on kits v3."
    )

    @classmethod
    def from_sbxoc_config(cls, config: SbxocPrepareConfig) -> Sbx3ocPrepareConfig:
        return cls(**vars(config))

    def to_action(self) -> Sbx3ocPrepareAction:
        return Sbx3ocPrepareAction(self)


@dataclass
class MsbocPrepareConfig(BasePrepareConfig):
    NAME: ClassVar[str] = "msboc"
    HELP: ClassVar[str] = "Prepare host for an OpenCode agent on Microsandbox."

    def to_action(self) -> MsbocPrepareAction:
        return MsbocPrepareAction(self)


@dataclass
class SbxocUnprepareConfig(BaseUnprepareConfig):
    NAME: ClassVar[str] = "sbxoc"
    HELP: ClassVar[str] = "Teardown setup for OpenCode agent on Docker Sandboxes."
    unlink_config: bool = field(default=False)
    remove_broken_symlinks: bool = field(default=False)

    @classmethod
    def extract_namespace(cls, namespace: Namespace) -> dict[str, Any]:
        return {
            **super().extract_namespace(namespace),
            "unlink_config": namespace.unlink_config,
            "remove_broken_symlinks": namespace.remove_broken_symlinks,
        }

    @classmethod
    def add_flags_to(cls, parser: ArgumentParser) -> ArgumentParser:
        parser = super().add_flags_to(parser)
        parser.add_argument(
            "-U",
            "--unlink-config",
            dest="unlink_config",
            action="store_true",
            help="Unlink docker sbx config. Do not use this flag if there are multiple docker sandbox harnesses running at the same time and you want to keep the config linked for them.",
        )
        parser.add_argument(
            "--remove-broken-symlinks",
            dest="remove_broken_symlinks",
            action="store_true",
            help="Remove broken symlinks when unlinking.",
        )
        return parser

    @classmethod
    def from_sbxoc_config(cls, config: SbxocUnprepareConfig) -> SbxocUnprepareConfig:
        return config

    def to_action(self) -> SbxocUnprepareAction:
        return Sbx3ocUnprepareConfig.from_sbxoc_config(self).to_action()


@dataclass
class SbxoldocUnprepareConfig(SbxocUnprepareConfig):
    NAME: ClassVar[str] = "sbxoldoc"
    HELP: ClassVar[str] = (
        "Teardown setup for OpenCode agent on Docker Sandboxes based on kits v1 and v2."
    )

    @classmethod
    def from_sbxoc_config(cls, config: SbxocUnprepareConfig) -> SbxoldocUnprepareConfig:
        return cls(**vars(config))

    def to_action(self) -> SbxoldocUnprepareAction:
        return SbxoldocUnprepareAction(self)


@dataclass
class Sbx3ocUnprepareConfig(SbxocUnprepareConfig):
    NAME: ClassVar[str] = "sbx3oc"
    HELP: ClassVar[str] = (
        "Teardown setup for OpenCode agent on Docker Sandboxes based on kits v3."
    )

    @classmethod
    def from_sbxoc_config(cls, config: SbxocUnprepareConfig) -> Sbx3ocUnprepareConfig:
        return cls(**vars(config))

    def to_action(self) -> Sbx3ocUnprepareAction:
        return Sbx3ocUnprepareAction(self)


@dataclass
class MsbocUnprepareConfig(BaseUnprepareConfig):
    NAME: ClassVar[str] = "msboc"
    HELP: ClassVar[str] = "Teardown setup for OpenCode agent on Microsandbox."

    def to_action(self) -> MsbocUnprepareAction:
        return MsbocUnprepareAction(self)


def _make_argparser() -> ArgumentParser:
    parser = BaseConfig.create_argparser()
    common_parent = BaseConfig.add_base_flags_to(ArgumentParser(add_help=False))
    build_parent = BaseBuildConfig.add_build_flags_to(
        ArgumentParser(add_help=False, parents=[common_parent])
    )
    prepare_parent = BasePrepareConfig.add_prepare_flags_to(
        ArgumentParser(add_help=False, parents=[common_parent])
    )
    unprepare_parent = BaseUnprepareConfig.add_unprepare_flags_to(
        ArgumentParser(add_help=False, parents=[common_parent])
    )

    cmd_subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = BaseBuildConfig.create_argparser(subparsers=cmd_subparsers)
    prepare_parser = BasePrepareConfig.create_argparser(subparsers=cmd_subparsers)
    unprepare_parser = BaseUnprepareConfig.create_argparser(subparsers=cmd_subparsers)

    common_subparser_args = {
        "dest": "setup",
        "required": True,
        "description": "Available sandbox setups.",
    }
    build_subparsers = build_parser.add_subparsers(**common_subparser_args)  # ty: ignore[no-matching-overload]
    prepare_subparsers = prepare_parser.add_subparsers(**common_subparser_args)  # ty: ignore[no-matching-overload]
    unprepare_subparsers = unprepare_parser.add_subparsers(**common_subparser_args)  # ty: ignore[no-matching-overload]

    for classes, subparsers, parent in [
        (
            [
                SbxocBuildConfig,
                SbxoldocBuildConfig,
                Sbx3ocBuildConfig,
                MsbocBuildConfig,
            ],
            build_subparsers,
            build_parent,
        ),
        (
            [
                SbxocPrepareConfig,
                SbxoldocPrepareConfig,
                Sbx3ocPrepareConfig,
                MsbocPrepareConfig,
            ],
            prepare_subparsers,
            prepare_parent,
        ),
        (
            [
                SbxocUnprepareConfig,
                SbxoldocUnprepareConfig,
                Sbx3ocUnprepareConfig,
                MsbocUnprepareConfig,
            ],
            unprepare_subparsers,
            unprepare_parent,
        ),
    ]:
        for cls in classes:
            p = cls.create_argparser(subparsers=subparsers, parents=[parent])
            cls.add_flags_to(p)

    return parser


CONFIG_MATCHING = {
    BaseBuildConfig.NAME: {
        SbxocBuildConfig.NAME: SbxocBuildConfig,
        SbxoldocBuildConfig.NAME: SbxoldocBuildConfig,
        Sbx3ocBuildConfig.NAME: Sbx3ocBuildConfig,
        MsbocBuildConfig.NAME: MsbocBuildConfig,
    },
    BasePrepareConfig.NAME: {
        SbxocPrepareConfig.NAME: SbxocPrepareConfig,
        SbxoldocPrepareConfig.NAME: SbxoldocPrepareConfig,
        Sbx3ocPrepareConfig.NAME: Sbx3ocPrepareConfig,
        MsbocPrepareConfig.NAME: MsbocPrepareConfig,
    },
    BaseUnprepareConfig.NAME: {
        SbxocUnprepareConfig.NAME: SbxocUnprepareConfig,
        SbxoldocUnprepareConfig.NAME: SbxoldocUnprepareConfig,
        Sbx3ocUnprepareConfig.NAME: Sbx3ocUnprepareConfig,
        MsbocUnprepareConfig.NAME: MsbocUnprepareConfig,
    },
}


def _parse_namespace(args: Namespace) -> BaseConfig:
    command: str = args.command
    setup: str = args.setup
    return CONFIG_MATCHING[command][setup].from_namespace(args)


@dataclass(frozen=True)
class BaseAction:
    config: BaseConfig

    def do(self) -> object:
        raise NotImplementedError("BaseAction.do is not implemented")

    def handle_exception(self, e: Exception) -> None:
        raise e

    def do_finally(self) -> None:
        logger.debug("BaseAction.do_finally is not implemented")

    def do_all(self) -> object | None:
        try:
            return self.do()
        except Exception as e:  # noqa: BLE001
            self.handle_exception(e)
        finally:
            self.do_finally()


@dataclass(frozen=True)
class BaseBuildAction(BaseAction):
    config: BaseBuildConfig

    def do_finally(self) -> None:
        os.chdir(ORIG_PWD)


@dataclass(frozen=True)
class BasePrepareAction(BaseAction):
    config: BasePrepareConfig


@dataclass(frozen=True)
class BaseUnprepareAction(BaseAction):
    config: BaseUnprepareConfig


@dataclass(frozen=True)
class SbxocBuildAction(BaseBuildAction):
    config: SbxocBuildConfig


@dataclass(frozen=True)
class SbxoldocBuildAction(SbxocBuildAction):
    config: SbxoldocBuildConfig

    def do(self) -> None:
        tag = self.config.tag
        logger.info(f"Building sbxoc:{tag or 'latest'}")

        os.chdir(SBXOLD_OPENCODE_DIR)
        build_config = _load_build_config(SBXOLD_OPENCODE_BUILD_ARGS, tag, "sbxoc")
        _write_build_env_from_config(
            SBXOLD_OPENCODE_BUILD_ENV, build_config, "SBXOC_VERSION"
        )

        build_cmd = [
            "docker",
            "compose",
            "-f",
            str(SBXOLD_OPENCODE_COMPOSE.absolute()),
            "--env-file",
            str(SBXOLD_OPENCODE_BUILD_ENV.absolute()),
            "build",
        ]
        _run_build(build_cmd, "docker build")

        image_name = f"sbxoc:{build_config['tag']}"
        image_shname = shlex.quote(image_name)
        template_path = SBXOLD_OPENCODE_TEMPLATES_DIR / f"{image_name}.tar"
        template_shpath = shlex.quote(str(template_path))
        materialize_flag = (
            " --materialize all" if "-docker-" in build_config["tag"] else ""
        )
        output = f"""# Run the following commands to export and use the image.

# Save image locally
acs_save_image() {{
    docker image save {image_shname} -o {template_shpath}
    echo Saved image to {template_shpath}
}}

# Import image into sbx
acs_load_template() {{
    sbx template load {template_shpath}
}}

# Create sandbox with custom image
acs_create_custom_sandbox() {{
    sbx create --template {image_shname} opencode
}}"""

        print_all_std(output)


@dataclass(frozen=True)
class Sbx3ocBuildAction(SbxocBuildAction):
    config: Sbx3ocBuildConfig

    def do(self) -> None:
        tag = self.config.tag

        if self.config.build_sbx3_universal:
            build_sbx3_common(tag)
            return

        logger.info(f"Nothing to build for sbx3oc:{tag or 'latest'}")

        """
        set_image_name = f"renoirtan/sbx3oc-set:{build_config['tag']}"
        logger.info(f"Building {set_image_name}")
        set_build_cmd = [
            "docker",
            "buildx",
            "build",
            str(SBX3_OPENCODE_SET_DIR.absolute()),
            "-f",
            str(SBX3_OPENCODE_SET_YAML.absolute()),
            "-t",
            set_image_name,
            "--build-arg",
            f"DDGS_TAG={build_environment['DDGS_TAG']}",
        ]
        logger.info(f"$ {shlex.join(map(shlex.quote, set_build_cmd))}")
        ddgs_build_process = Popen(set_build_cmd, stdout=PIPE, stderr=STDOUT)
        if ddgs_build_process.stdout:
            for line in ddgs_build_process.stdout:
                logger.info(line.decode(encoding="utf-8").rstrip())
        else:
            logger.info("No output from docker buildx build")
        set_build_ret = ddgs_build_process.wait()
        if set_build_ret != 0:
            raise ChildProcessError(f"docker buildx build returned {set_build_ret}")
        logger.info("Build successful")
        """

        # set_image_shname = shlex.quote(set_image_name)
        set_image_shname = shlex.quote(str(SBX3_OPENCODE_SET_DIR))
        output = f"""# Run the following commands to export and use the image.

# Create an opencode sandbox
acs_create_sandbox() {{
    sbx create opencode --kit {set_image_shname} "$@"
}}"""

        print_all_std(output)


@dataclass(frozen=True)
class MsbocBuildAction(BaseBuildAction):
    config: MsbocBuildConfig

    def do(self) -> None:
        tag = self.config.tag
        logger.info(f"Building msboc:{tag or 'latest'}")
        os.chdir(MSB_OPENCODE_DIR)
        build_config = _load_build_config(MSB_OPENCODE_BUILD_ARGS, tag, "msboc")
        _write_build_env_from_config(
            MSB_OPENCODE_BUILD_ENV, build_config, "MBSOC_VERSION"
        )

        build_cmd = [
            "docker",
            "compose",
            "-f",
            str(MSB_OPENCODE_COMPOSE.absolute()),
            "--env-file",
            str(MSB_OPENCODE_BUILD_ENV.absolute()),
            "build",
        ]
        _run_build(build_cmd, "docker build")

        image_name = f"msboc:{build_config['tag']}"
        image_shname = shlex.quote(image_name)
        MSB_OPENCODE_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
        template_path = MSB_OPENCODE_TEMPLATES_DIR / f"{image_name}.tar"
        template_shpath = shlex.quote(str(template_path))
        materialize_flag = (
            " --materialize all" if "-docker-" in build_config["tag"] else ""
        )
        output = f"""# Run the following commands to export and use the image.

# Save image locally
acs_save_image() {{
  docker image save {image_shname} -o {template_shpath}
  echo Saved image to {template_shpath}
}}

# Import image into microsandbox
acs_load_image() {{
  msb load --input {template_shpath}{materialize_flag}
}}"""
        print_all_std(output)


@dataclass(frozen=True)
class SbxocPrepareAction(BasePrepareAction):
    config: SbxocPrepareConfig


@dataclass(frozen=True)
class SbxoldocPrepareAction(SbxocPrepareAction):
    config: SbxoldocPrepareConfig

    def do(self) -> None:
        logger.info("Preparing docker sbx opencode")
        image_name = f"sbxoc:{self.config.tag}" if self.config.tag else "sbxoc"
        dir_links = AcsDirLink.parse_dir_links(self.config.dirs)
        _link_all(SBXOLD_OPENCODE_COMMON_LINKS, dir_links, self.config.pretend)

        unprepare_shcmd = list(sys.argv)
        unprepare_shcmd[sys.argv.index(str(BasePrepareConfig.NAME))] = (
            BaseUnprepareConfig.NAME
        )
        unprepare_shlex = shlex.join(unprepare_shcmd)

        create_shcmd = [
            "sbx",
            "create",
            "opencode",
            "template",
            image_name,
            "--kit",
            str(SBXOLD_OPENCODE_KIT_DEST),
        ]
        for d in dir_links:
            create_shcmd.append(str(d.dest_path))
        create_shcmd.append(str(SBX_OPENCODE_CONFIG_DEST))
        create_shcmd.append(str(UNIVERSAL_CONFIG_DEST))
        create_shlex = shlex.join(create_shcmd)

        output = f"""# You may find the following commands helpful
# To source these command variables, do source <(./acs.py ...)
# Then for example, acs_unprepare -U

# Unlink config
acs_unprepare() {{
  {unprepare_shlex} $@
}}

# Create the harness
acs_create() {{
  {create_shlex} $@
}}"""
        print_all_std(output)


@dataclass(frozen=True)
class Sbx3ocPrepareAction(SbxocPrepareAction):
    config: Sbx3ocPrepareConfig

    def _resolve_kit_args(self) -> list[str]:
        tag = self.config.tag
        build_config = _load_build_config(SBX3_UNIVERSAL_BUILD_ARGS, tag, "sbx3")
        core_tag = build_config["environment"]["CORE_TAG"]
        ddgs_tag = build_config["environment"]["DDGS_TAG"]
        return ["--kit-arg", f"coreTag={core_tag}", "--kit-arg", f"ddgsTag={ddgs_tag}"]

    def do(self) -> None:
        logger.info("Preparing docker sbx3 opencode")
        kit_args = self._resolve_kit_args()
        dir_links = AcsDirLink.parse_dir_links(self.config.dirs)
        _link_all(SBX3_OPENCODE_COMMON_LINKS, dir_links, self.config.pretend)

        unprepare_shcmd = list(sys.argv)
        unprepare_shcmd[sys.argv.index(str(BasePrepareConfig.NAME))] = (
            BaseUnprepareConfig.NAME
        )
        unprepare_shlex = shlex.join(unprepare_shcmd)

        create_shcmd = ["sbx", "create", "sbx/opencode", "--name", "my-sandbox"]
        for d in dir_links:
            create_shcmd.append(str(d.dest_path))
        create_shcmd.append(str(SBX_OPENCODE_CONFIG_DEST))
        create_shcmd.append(str(UNIVERSAL_CONFIG_DEST))
        create_shlex = shlex.join(create_shcmd)

        addkit_shcmd = ["sbx", "kit", "add", "my-sandbox", str(SBX3_OPENCODE_SET_DIR)]
        addkit_shcmd.extend(kit_args)
        addkit_shlex = shlex.join(addkit_shcmd)

        # TODO: allow acs_create to separate additional args for create and addkit
        output = f"""# You may find the following commands helpful
# To source these command variables, do source <(./acs.py ...)
# Then for example, acs_unprepare -U

# Unlink config
acs_unprepare() {{
  {unprepare_shlex} $@
}}

# Create the harness
acs_create() {{
  {create_shlex}
  {addkit_shlex}
}}"""
        print_all_std(output)


@dataclass(frozen=True)
class MsbocPrepareAction(BasePrepareAction):
    config: MsbocPrepareConfig

    def do(self) -> None:
        logger.info("Preparing microsandbox opencode")
        if "-docker-" in self.config.tag:
            self._prepare_docker()
        else:
            self._prepare_normal()

    def _prepare_normal(self) -> None:
        self._prepare(
            [
                (
                    "acs_create",
                    """    --cpus 2 \\
    --memory 4G \\
    --root-disk 4G \\""",
                )
            ]
        )

    def _prepare_docker(self) -> None:
        self._prepare(
            [
                (
                    "acs_create_owned",
                    """    --cpus 4 \\
    --memory 8G \\
    --root-disk 4G \\
    --mount-owned /var/lib/docker:kind=disk,size=20G \\""",
                ),
                (
                    "acs_create_flat",
                    """    --cpus 4 \\
    --memory 8G \\
    --root-disk flat:20G \\""",
                ),
            ]
        )

    def _prepare(self, variants: list[tuple[str, str]]) -> None:
        image_name = f"msboc:{self.config.tag}" if self.config.tag else "msboc"
        image_name = shlex.quote(image_name)
        dir_links = AcsDirLink.parse_dir_links(self.config.dirs)
        dir_mounts = [l.as_msb_mount_str() for l in dir_links]
        mount_flags = "".join(f"\n    --mount-dir {d} \\" for d in dir_mounts)
        workdir_path = dir_links[0].dest_path if dir_links else None
        workdir = workdir_path or Path("/home/agent")
        workdir_flag = f"\n    --workdir {shlex.quote(str(workdir))} \\"
        container_name = shlex.quote(
            "opencode" + (f"-{workdir_path.name}" if workdir_path is not None else "")
        )
        config_mount = shlex.quote(
            f"{MSB_OPENCODE_CONFIG_SRC}:/home/agent/.config/opencode:rw"
        )
        universal_mount = shlex.quote(f"{UNIVERSAL_CONFIG_SRC}:/home/agent/.agents:rw")
        create_functions = "\n\n".join(
            f"""# Example: create the microsandbox
{name}() {{
  msb create \\
    --name {container_name} \\
    --replace \\
{resource_flags}
    --pull never \\
    --net "public,private,host" \\
    --mount-dir {config_mount} \\
    --mount-dir {universal_mount} \\{mount_flags}{workdir_flag}
    {image_name} "$@"
}}"""
            for name, resource_flags in variants
        )
        output = f"""{create_functions}

# Run OpenCode in the created sandbox
acs_exec() {{
  msb exec -t {container_name} -- opencode "$@"
}}"""
        if "-docker-" in self.config.tag:
            start_dockerd = shlex.quote("exec sudo dockerd >/tmp/dockerd.log 2>&1")
            wait_dockerd = shlex.quote(
                'timeout 60 sh -c "until docker info >/dev/null 2>&1; do sleep 1; done"'
                " || { cat /tmp/dockerd.log; exit 1; }"
            )
            output += f"""

# Start the Docker daemon in the created sandbox
acs_dockerd() {{
  msb exec -d {container_name} -- sh -c {start_dockerd}
  msb exec {container_name} -- sh -c {wait_dockerd}
}}"""
        print_all_std(output)


@dataclass(frozen=True)
class SbxocUnprepareAction(BaseUnprepareAction):
    config: SbxocUnprepareConfig

    COMMON_LINKS: ClassVar[list[AcsDirLink]] = []
    LABEL: ClassVar[str] = ""

    def do(self) -> None:
        logger.info(f"Unpreparing {self.LABEL}")
        dir_links = AcsDirLink.parse_dir_links(self.config.dirs)
        _unlink_all(
            self.COMMON_LINKS,
            dir_links,
            self.config.pretend,
            self.config.unlink_config,
            self.config.remove_broken_symlinks,
        )


@dataclass(frozen=True)
class SbxoldocUnprepareAction(SbxocUnprepareAction):
    config: SbxoldocUnprepareConfig

    COMMON_LINKS: ClassVar[list[AcsDirLink]] = SBXOLD_OPENCODE_COMMON_LINKS
    LABEL: ClassVar[str] = "docker sbx opencode"


@dataclass(frozen=True)
class Sbx3ocUnprepareAction(SbxocUnprepareAction):
    config: Sbx3ocUnprepareConfig

    COMMON_LINKS: ClassVar[list[AcsDirLink]] = SBX3_OPENCODE_COMMON_LINKS
    LABEL: ClassVar[str] = "docker sbx3 opencode"


@dataclass(frozen=True)
class MsbocUnprepareAction(BaseUnprepareAction):
    config: MsbocUnprepareConfig

    def do(self) -> None:
        logger.warning("Unpreparing microsandbox opencode is not implemented")


def _link_all(
    links: Iterable[AcsDirLink], dir_links: Iterable[AcsDirLink], pretend: bool
) -> None:
    logger.info("Linking opencode config")
    for link in links:
        link.link(pretend=pretend)
    logger.info("Linking additional directories")
    for d in dir_links:
        d.link(pretend=pretend)


def _unlink_all(
    links: Iterable[AcsDirLink],
    dir_links: Iterable[AcsDirLink],
    pretend: bool,
    unlink_config: bool,
    remove_broken: bool,
) -> None:
    if unlink_config:
        logger.info("Unlinking opencode config")
        for link in links:
            link.unlink(pretend=pretend, remove_broken=remove_broken)
    logger.info("Unlinking additional directories")
    for d in dir_links:
        d.unlink(pretend=pretend, remove_broken=remove_broken)


def _load_build_config(path: Path, tag: str | None, label: str) -> dict[str, Any]:
    with path.open("r") as baf:
        logger.debug(f"Opening {path}")
        build_args = yaml.load(baf, Loader=yaml.CLoader)
    ba_configs = build_args.get("configs")
    if type(ba_configs) is not list:
        raise ValueError(f"Bad {path}")
    if tag:
        build_config = next((bc for bc in ba_configs if bc["tag"] == tag), None)
    else:
        build_config = ba_configs[-1]
    if build_config is None:
        raise ValueError(f"Could not find {label}:{tag}")
    logger.debug(f"Found config for {build_config['tag']}")
    return build_config


def _run_build(cmd: list[str], what: str) -> None:
    logger.info(f"$ {shlex.join(cmd)}")
    process = Popen(cmd, stdout=PIPE, stderr=STDOUT)
    if process.stdout:
        for line in process.stdout:
            logger.info(line.decode(encoding="utf-8").rstrip())
    else:
        logger.info(f"No output from {what}")
    ret = process.wait()
    if ret != 0:
        raise ChildProcessError(f"{what} returned {ret}")
    logger.info("Build successful")


def _write_env_file(
    path: Path, build_env: dict[str, Any], tag: str, version_key: str
) -> None:
    lines = [f"{k}={shlex.quote(v)}\n" for k, v in build_env.items()]
    lines.append(f"{version_key}={tag}\n")
    with path.open("w") as bef:
        logger.info(f"Writing config for {tag} in .env")
        bef.writelines(lines)


def _write_build_env_from_config(
    path: Path, build_config: dict[str, Any], version_key: str
) -> None:
    build_env = dict(build_config["environment"])
    dockerfile = build_config.get("dockerfile")
    if dockerfile is not None:
        build_env["DOCKERFILE"] = dockerfile
    _write_env_file(path, build_env, build_config["tag"], version_key)


def build_sbx3_common(tag: str | None = None):
    logger.info(f"Building sbx3:{tag or 'latest'}")
    build_config = _load_build_config(SBX3_UNIVERSAL_BUILD_ARGS, tag, "sbx3")
    build_environment = build_config["environment"]

    ddgs_image_name = f"docker.io/renoirtan/ddgs-mixin:{build_environment['DDGS_TAG']}"

    logger.info(f"Building renoirtan/ddgs-mixin:{build_environment['DDGS_TAG']}")
    ddgs_build_cmd = [
        "docker",
        "buildx",
        "build",
        str(SBX3_DDGSMIXIN_DIR.absolute()),
        "-f",
        str(SBX3_DDGSMIXIN_YAML.absolute()),
        "-t",
        ddgs_image_name,
        "--build-arg",
        f"DDGS_BRANCH={build_environment['DDGS_BRANCH']}",
        "--build-arg",
        f"SHELL_TAG={build_environment['SHELL_TAG']}",
    ]
    _run_build(ddgs_build_cmd, "docker buildx build")

    core_image_name = f"docker.io/renoirtan/core-mixin:{build_environment['CORE_TAG']}"
    logger.info(f"Building renoirtan/core-mixin:{build_environment['CORE_TAG']}")
    core_build_cmd = [
        "docker",
        "buildx",
        "build",
        str(SBX3_COREMIXIN_DIR.absolute()),
        "-f",
        str(SBX3_COREMIXIN_YAML.absolute()),
        "-t",
        core_image_name,
        "--build-arg",
        f"SHELL_TAG={build_environment['SHELL_TAG']}",
        "--build-arg",
        f"UV_TAG={build_environment['UV_TAG']}",
    ]
    _run_build(core_build_cmd, "docker buildx build")

    output = f"""# Run the following commands to create an agent that uses the universal kits.

# Create a universal sandbox
acs_create_sandbox() {{
    sbx create shell --kit {shlex.quote(core_image_name)} --kit {shlex.quote(ddgs_image_name)} "$@"
}}"""

    print_all_std(output)


def main():
    args = _make_argparser().parse_args()
    config = _parse_namespace(args)
    logger.debug(config)
    action = config.to_action()
    action.do_all()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.error("An error occurred", exc_info=True)  # ruff: ignore[G201]
