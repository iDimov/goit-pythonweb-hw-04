"""Асинхронне сортування файлів за розширенням."""

import argparse
import asyncio
import logging
from pathlib import Path
import shutil
import aiofiles
import aiofiles.os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_sorter.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


async def read_folder(source_path: Path) -> list[Path]:
    """Рекурсивно читає всі файли з папки та підпапок."""
    files = []
    
    try:
        if not await aiofiles.os.path.exists(source_path):
            logger.error(f"Вихідна папка не існує: {source_path}")
            return files
            
        if not await aiofiles.os.path.isdir(source_path):
            logger.error(f"Вказаний шлях не є папкою: {source_path}")
            return files
        
        entries = await asyncio.to_thread(lambda: list(source_path.iterdir()))
        
        for entry in entries:
            if await aiofiles.os.path.isfile(entry):
                files.append(entry)
                logger.info(f"Знайдено файл: {entry.name}")
            elif await aiofiles.os.path.isdir(entry):
                subfolder_files = await read_folder(entry)
                files.extend(subfolder_files)
                
    except Exception as e:
        logger.error(f"Помилка при читанні папки {source_path}: {e}")
    
    return files


async def copy_file(file_path: Path, output_folder: Path) -> None:
    """Копіює файл у підпапку на основі розширення."""
    try:
        extension = file_path.suffix[1:] if file_path.suffix else 'no_extension'
        target_dir = output_folder / extension
        await asyncio.to_thread(target_dir.mkdir, parents=True, exist_ok=True)
        
        target_path = target_dir / file_path.name
        counter = 1
        while await aiofiles.os.path.exists(target_path):
            stem = file_path.stem
            target_path = target_dir / f"{stem}_{counter}{file_path.suffix}"
            counter += 1
        
        await asyncio.to_thread(shutil.copy2, file_path, target_path)
        logger.info(f"Скопійовано: {file_path.name} -> {extension}/{target_path.name}")
        
    except Exception as e:
        logger.error(f"Помилка при копіюванні файлу {file_path}: {e}")


async def sort_files(source_folder: Path, output_folder: Path) -> None:
    """Сортує файли з вихідної папки в цільову."""
    logger.info(f"Початок сортування файлів з {source_folder} в {output_folder}")
    await asyncio.to_thread(output_folder.mkdir, parents=True, exist_ok=True)
    
    files = await read_folder(source_folder)
    logger.info(f"Знайдено файлів: {len(files)}")
    
    tasks = [copy_file(file, output_folder) for file in files]
    await asyncio.gather(*tasks)
    
    logger.info("Сортування завершено!")


def main():
    parser = argparse.ArgumentParser(description='Асинхронне сортування файлів за розширенням')
    parser.add_argument('source', type=str, help='Шлях до вихідної папки з файлами')
    parser.add_argument('output', type=str, help='Шлях до цільової папки')
    
    args = parser.parse_args()
    source_folder = Path(args.source)
    output_folder = Path(args.output)
    
    try:
        asyncio.run(sort_files(source_folder, output_folder))
    except KeyboardInterrupt:
        logger.info("Програма перервана користувачем")
    except Exception as e:
        logger.error(f"Критична помилка: {e}")


if __name__ == "__main__":
    main()
