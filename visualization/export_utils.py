"""
High-resolution export functionality for the solar energy mapping system.

This module provides publication-quality image export with support for multiple
formats (PNG, PDF, SVG) and customizable resolution settings.
"""

import os
import logging
from pathlib import Path
from typing import Tuple, Optional, Dict, Any, List, Union
import matplotlib.pyplot as plt
import matplotlib.backends.backend_pdf as pdf_backend
import matplotlib.backends.backend_svg as svg_backend
from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


class HighResolutionExporter:
    """
    High-resolution exporter for publication-quality map images.
    
    Supports multiple output formats with customizable resolution and
    publication-ready settings for academic research use.
    """
    
    # Default export settings for different formats
    DEFAULT_SETTINGS = {
        'png': {
            'dpi': 300,
            'format': 'png',
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none',
            'transparent': False,
            'pad_inches': 0.1
        },
        'pdf': {
            'dpi': 300,
            'format': 'pdf',
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none',
            'transparent': False,
            'pad_inches': 0.1,
            'metadata': {
                'Title': 'Solar Energy Mapping Analysis',
                'Author': 'Solar Energy Mapping System',
                'Subject': 'Solar potential analysis',
                'Creator': 'Python matplotlib',
                'Producer': 'Solar Energy Mapping System'
            }
        },
        'svg': {
            'dpi': 300,
            'format': 'svg',
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none',
            'transparent': False,
            'pad_inches': 0.1
        },
        'eps': {
            'dpi': 300,
            'format': 'eps',
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none',
            'transparent': False,
            'pad_inches': 0.1
        },
        'tiff': {
            'dpi': 300,
            'format': 'tiff',
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none',
            'transparent': False,
            'pad_inches': 0.1,
            'pil_kwargs': {'compression': 'tiff_lzw'}
        }
    }
    
    # Publication-ready DPI settings
    DPI_PRESETS = {
        'screen': 72,
        'print': 300,
        'high_quality': 600,
        'publication': 300,
        'poster': 150,
        'web': 96
    }
    
    def __init__(self, output_dir: Optional[str] = None):
        """
        Initialize the high-resolution exporter.
        
        Args:
            output_dir: Base output directory for exported files
        """
        self.output_dir = Path(output_dir) if output_dir else Path.cwd()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Track exported files
        self.exported_files = []
        
    def export_figure(self,
                     figure: Figure,
                     filename: str,
                     formats: Union[str, List[str]] = 'png',
                     dpi: Union[int, str] = 'publication',
                     custom_settings: Optional[Dict[str, Any]] = None,
                     create_subdirs: bool = True) -> List[str]:
        """
        Export a matplotlib figure in one or more formats.
        
        Args:
            figure: Matplotlib figure to export
            filename: Base filename (without extension)
            formats: Format(s) to export ('png', 'pdf', 'svg', etc.) or list of formats
            dpi: DPI setting (int or preset name)
            custom_settings: Custom export settings to override defaults
            create_subdirs: Create subdirectories for each format
            
        Returns:
            List of exported file paths
        """
        # Normalize formats to list
        if isinstance(formats, str):
            formats = [formats]
        
        # Resolve DPI setting
        if isinstance(dpi, str):
            if dpi not in self.DPI_PRESETS:
                logger.warning(f"Unknown DPI preset '{dpi}', using 'publication'")
                dpi = self.DPI_PRESETS['publication']
            else:
                dpi = self.DPI_PRESETS[dpi]
        
        exported_paths = []
        
        for fmt in formats:
            if fmt not in self.DEFAULT_SETTINGS:
                logger.warning(f"Unsupported format '{fmt}', skipping")
                continue
            
            # Get export settings for this format
            settings = self.DEFAULT_SETTINGS[fmt].copy()
            settings['dpi'] = dpi
            
            # Apply custom settings if provided
            if custom_settings:
                settings.update(custom_settings)
            
            # Create output path
            if create_subdirs:
                format_dir = self.output_dir / fmt
                format_dir.mkdir(exist_ok=True)
                output_path = format_dir / f"{filename}.{fmt}"
            else:
                output_path = self.output_dir / f"{filename}.{fmt}"
            
            try:
                # Export the figure
                self._export_single_format(figure, output_path, settings)
                exported_paths.append(str(output_path))
                self.exported_files.append(str(output_path))
                
                logger.info(f"Exported {fmt.upper()} to {output_path}")
                
            except Exception as e:
                logger.error(f"Failed to export {fmt.upper()}: {e}")
                continue
        
        return exported_paths
    
    def _export_single_format(self, figure: Figure, output_path: Path, settings: Dict[str, Any]):
        """
        Export figure in a single format with specified settings.
        
        Args:
            figure: Matplotlib figure
            output_path: Output file path
            settings: Export settings dictionary
        """
        # Extract format-specific settings
        fmt = settings.pop('format')
        metadata = settings.pop('metadata', None)
        pil_kwargs = settings.pop('pil_kwargs', {})
        
        # Set figure DPI
        figure.set_dpi(settings['dpi'])
        
        # Handle format-specific export
        if fmt == 'pdf' and metadata:
            # PDF with metadata
            with pdf_backend.PdfPages(output_path, metadata=metadata) as pdf:
                pdf.savefig(figure, **{k: v for k, v in settings.items() if k != 'dpi'})
        elif fmt == 'tiff' and pil_kwargs:
            # TIFF with PIL-specific options
            figure.savefig(output_path, pil_kwargs=pil_kwargs, **settings)
        else:
            # Standard export
            figure.savefig(output_path, **{k: v for k, v in settings.items() if k != 'dpi'})
    
    def export_multiple_figures(self,
                               figures: Dict[str, Figure],
                               base_filename: str,
                               formats: Union[str, List[str]] = 'png',
                               dpi: Union[int, str] = 'publication',
                               custom_settings: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
        """
        Export multiple figures with consistent settings.
        
        Args:
            figures: Dictionary of figure names to Figure objects
            base_filename: Base filename prefix
            formats: Format(s) to export
            dpi: DPI setting
            custom_settings: Custom export settings
            
        Returns:
            Dictionary mapping figure names to lists of exported file paths
        """
        exported_files = {}
        
        for fig_name, figure in figures.items():
            filename = f"{base_filename}_{fig_name}"
            paths = self.export_figure(
                figure, filename, formats, dpi, custom_settings
            )
            exported_files[fig_name] = paths
        
        logger.info(f"Exported {len(figures)} figures in {len(formats) if isinstance(formats, list) else 1} format(s)")
        
        return exported_files
    
    def create_publication_package(self,
                                  figures: Dict[str, Figure],
                                  package_name: str,
                                  include_formats: List[str] = ['png', 'pdf', 'svg'],
                                  dpi: Union[int, str] = 'publication',
                                  create_readme: bool = True) -> str:
        """
        Create a complete publication package with multiple formats.
        
        Args:
            figures: Dictionary of figure names to Figure objects
            package_name: Name for the publication package
            include_formats: List of formats to include
            dpi: DPI setting for all exports
            create_readme: Create a README file with export information
            
        Returns:
            Path to the created package directory
        """
        # Create package directory
        package_dir = self.output_dir / package_name
        package_dir.mkdir(exist_ok=True)
        
        # Temporarily change output directory
        original_output_dir = self.output_dir
        self.output_dir = package_dir
        
        try:
            # Export all figures in all formats
            all_exported = {}
            for fmt in include_formats:
                format_exports = self.export_multiple_figures(
                    figures, package_name, fmt, dpi
                )
                all_exported[fmt] = format_exports
            
            # Create README if requested
            if create_readme:
                self._create_package_readme(package_dir, all_exported, dpi)
            
            logger.info(f"Created publication package at {package_dir}")
            
        finally:
            # Restore original output directory
            self.output_dir = original_output_dir
        
        return str(package_dir)
    
    def _create_package_readme(self,
                              package_dir: Path,
                              exported_files: Dict[str, Dict[str, List[str]]],
                              dpi: Union[int, str]):
        """Create a README file for the publication package."""
        readme_path = package_dir / "README.txt"
        
        with open(readme_path, 'w') as f:
            f.write("Solar Energy Mapping System - Publication Package\n")
            f.write("=" * 50 + "\n\n")
            
            f.write(f"Export Settings:\n")
            f.write(f"- DPI: {dpi}\n")
            f.write(f"- Formats: {', '.join(exported_files.keys())}\n")
            f.write(f"- Total files: {sum(len(files) for format_files in exported_files.values() for files in format_files.values())}\n\n")
            
            f.write("File Structure:\n")
            for fmt, format_files in exported_files.items():
                f.write(f"\n{fmt.upper()} Files:\n")
                for fig_name, file_paths in format_files.items():
                    for path in file_paths:
                        rel_path = Path(path).relative_to(package_dir)
                        f.write(f"  - {rel_path}\n")
            
            f.write("\nFormat Descriptions:\n")
            f.write("- PNG: Raster format, best for web and presentations\n")
            f.write("- PDF: Vector format, ideal for publications and printing\n")
            f.write("- SVG: Vector format, editable and scalable\n")
            f.write("- EPS: Vector format, traditional for academic publications\n")
            f.write("- TIFF: High-quality raster format with compression\n")
    
    def get_format_recommendations(self, use_case: str) -> Dict[str, Any]:
        """
        Get format recommendations for different use cases.
        
        Args:
            use_case: Use case ('publication', 'presentation', 'web', 'poster', 'thesis')
            
        Returns:
            Dictionary with recommended formats and settings
        """
        recommendations = {
            'publication': {
                'formats': ['pdf', 'eps'],
                'dpi': 'publication',
                'description': 'Vector formats for academic journals'
            },
            'presentation': {
                'formats': ['png', 'svg'],
                'dpi': 'screen',
                'description': 'High-quality raster and scalable vector'
            },
            'web': {
                'formats': ['png', 'svg'],
                'dpi': 'web',
                'description': 'Web-optimized formats'
            },
            'poster': {
                'formats': ['png', 'pdf'],
                'dpi': 'poster',
                'description': 'Large format printing'
            },
            'thesis': {
                'formats': ['pdf', 'png'],
                'dpi': 'publication',
                'description': 'Thesis and dissertation use'
            },
            'all': {
                'formats': ['png', 'pdf', 'svg'],
                'dpi': 'publication',
                'description': 'Complete package for all uses'
            }
        }
        
        if use_case not in recommendations:
            logger.warning(f"Unknown use case '{use_case}', using 'publication'")
            use_case = 'publication'
        
        return recommendations[use_case]
    
    def optimize_figure_for_export(self, figure: Figure, target_format: str = 'png') -> Figure:
        """
        Optimize figure settings for high-quality export.
        
        Args:
            figure: Matplotlib figure to optimize
            target_format: Target export format
            
        Returns:
            Optimized figure
        """
        # Set high-quality rendering
        figure.set_dpi(300)
        
        # Optimize for vector formats
        if target_format in ['pdf', 'svg', 'eps']:
            # Use vector-friendly settings
            for ax in figure.get_axes():
                # Reduce line complexity for vector formats
                for line in ax.get_lines():
                    if hasattr(line, 'set_rasterized'):
                        line.set_rasterized(False)
                
                # Optimize text rendering - get all text objects from the axes
                text_objects = []
                text_objects.extend(ax.texts)  # Direct text objects
                text_objects.append(ax.title)  # Title
                text_objects.append(ax.xaxis.label)  # X-axis label
                text_objects.append(ax.yaxis.label)  # Y-axis label
                text_objects.extend(ax.get_xticklabels())  # X-tick labels
                text_objects.extend(ax.get_yticklabels())  # Y-tick labels
                
                for text in text_objects:
                    if text and hasattr(text, 'get_fontsize'):
                        text.set_fontsize(text.get_fontsize())  # Ensure font size is set
        
        # Optimize for raster formats
        elif target_format in ['png', 'tiff', 'jpg']:
            # Use raster-friendly settings
            for ax in figure.get_axes():
                # Rasterize complex elements for better file size
                for collection in ax.collections:
                    if hasattr(collection, 'set_rasterized'):
                        collection.set_rasterized(True)
        
        # Ensure tight layout
        figure.tight_layout()
        
        return figure
    
    def get_export_summary(self) -> Dict[str, Any]:
        """
        Get summary of all exported files.
        
        Returns:
            Dictionary with export summary information
        """
        if not self.exported_files:
            return {'total_files': 0, 'formats': [], 'files': []}
        
        # Analyze exported files
        formats = set()
        file_sizes = {}
        
        for file_path in self.exported_files:
            path = Path(file_path)
            if path.exists():
                formats.add(path.suffix[1:])  # Remove the dot
                file_sizes[file_path] = path.stat().st_size
        
        total_size = sum(file_sizes.values())
        
        return {
            'total_files': len(self.exported_files),
            'formats': sorted(list(formats)),
            'files': self.exported_files,
            'file_sizes': file_sizes,
            'total_size_bytes': total_size,
            'total_size_mb': total_size / (1024 * 1024),
            'output_directory': str(self.output_dir)
        }
    
    def clear_export_history(self):
        """Clear the list of exported files."""
        self.exported_files.clear()
        logger.info("Export history cleared")


def create_exporter(output_dir: Optional[str] = None) -> HighResolutionExporter:
    """
    Convenience function to create a high-resolution exporter.
    
    Args:
        output_dir: Output directory for exported files
        
    Returns:
        HighResolutionExporter instance
    """
    return HighResolutionExporter(output_dir)


def export_figure_simple(figure: Figure,
                        filename: str,
                        output_dir: Optional[str] = None,
                        formats: Union[str, List[str]] = 'png',
                        dpi: Union[int, str] = 'publication') -> List[str]:
    """
    Simple convenience function to export a figure.
    
    Args:
        figure: Matplotlib figure to export
        filename: Base filename (without extension)
        output_dir: Output directory
        formats: Format(s) to export
        dpi: DPI setting
        
    Returns:
        List of exported file paths
    """
    exporter = HighResolutionExporter(output_dir)
    return exporter.export_figure(figure, filename, formats, dpi)


def create_publication_ready_export(figures: Dict[str, Figure],
                                   package_name: str,
                                   output_dir: Optional[str] = None,
                                   use_case: str = 'publication') -> str:
    """
    Create a publication-ready export package.
    
    Args:
        figures: Dictionary of figure names to Figure objects
        package_name: Name for the export package
        output_dir: Output directory
        use_case: Use case for format recommendations
        
    Returns:
        Path to the created package directory
    """
    exporter = HighResolutionExporter(output_dir)
    recommendations = exporter.get_format_recommendations(use_case)
    
    return exporter.create_publication_package(
        figures, package_name, 
        recommendations['formats'], 
        recommendations['dpi']
    )


def validate_export_settings(settings: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate export settings dictionary.
    
    Args:
        settings: Export settings to validate
        
    Returns:
        Tuple of (is_valid, message)
    """
    required_keys = ['dpi', 'format', 'bbox_inches']
    
    for key in required_keys:
        if key not in settings:
            return False, f"Missing required setting: {key}"
    
    # Validate DPI
    if not isinstance(settings['dpi'], (int, float)) or settings['dpi'] <= 0:
        return False, "DPI must be a positive number"
    
    # Validate format
    valid_formats = ['png', 'pdf', 'svg', 'eps', 'tiff', 'jpg']
    if settings['format'] not in valid_formats:
        return False, f"Format must be one of: {', '.join(valid_formats)}"
    
    return True, "Settings validation passed"