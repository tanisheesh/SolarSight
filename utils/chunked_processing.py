"""
Utilities for chunked processing of large geospatial datasets.

This module provides helper functions and decorators for processing large
arrays and raster data in memory-efficient chunks.
"""

import numpy as np
import rasterio
from typing import Iterator, Tuple, Callable, Optional, Any, Dict, List
from functools import wraps
import logging

from pipeline.memory_manager import MemoryManager

logger = logging.getLogger(__name__)


def chunked_array_operation(chunk_size_mb: Optional[float] = None):
    """
    Decorator for automatically chunking array operations.
    
    Args:
        chunk_size_mb: Target chunk size in MB. If None, uses memory manager default.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Extract array arguments
            arrays = []
            array_indices = []
            
            for i, arg in enumerate(args):
                if isinstance(arg, np.ndarray):
                    arrays.append(arg)
                    array_indices.append(i)
            
            # If no arrays found, execute normally
            if not arrays:
                return func(*args, **kwargs)
            
            # Use memory manager for chunking
            memory_manager = MemoryManager()
            
            # Find the largest array to determine chunking strategy
            largest_array = max(arrays, key=lambda x: x.nbytes)
            
            # Check if chunking is needed
            array_size_mb = largest_array.nbytes / (1024**2)
            target_chunk_mb = chunk_size_mb or memory_manager.chunk_size_mb
            
            if array_size_mb <= target_chunk_mb:
                # No chunking needed
                return func(*args, **kwargs)
            
            # Process in chunks
            logger.info(f"Processing {array_size_mb:.1f}MB array in chunks")
            
            chunk_shape = memory_manager.calculate_optimal_chunk_size(
                largest_array.shape, largest_array.dtype
            )
            
            # Create output array (assume same shape as input for now)
            result_shape = largest_array.shape
            result_dtype = largest_array.dtype
            
            # Try to infer output characteristics from a small test
            try:
                test_chunk = largest_array[:min(10, largest_array.shape[0])]
                test_args = list(args)
                test_args[array_indices[0]] = test_chunk
                test_result = func(*test_args, **kwargs)
                
                if isinstance(test_result, np.ndarray):
                    result_dtype = test_result.dtype
                    # Assume output shape matches input shape for spatial operations
                    result_shape = largest_array.shape
            except Exception as e:
                logger.warning(f"Could not infer output characteristics: {e}")
            
            # Initialize result array
            result = np.empty(result_shape, dtype=result_dtype)
            
            # Process chunks
            chunks = list(memory_manager.generate_chunks(largest_array.shape, chunk_shape))
            
            for chunk_info in chunks:
                # Extract chunk slices
                slices = tuple(slice(s, e) for s, e in zip(chunk_info.start_indices, chunk_info.end_indices))
                
                # Prepare chunked arguments
                chunked_args = list(args)
                for i in array_indices:
                    chunked_args[i] = args[i][slices]
                
                # Process chunk
                chunk_result = func(*chunked_args, **kwargs)
                
                # Store result
                if isinstance(chunk_result, np.ndarray):
                    result[slices] = chunk_result
                else:
                    # For non-array results, we can't chunk - return original function
                    logger.warning("Function returned non-array result, cannot chunk")
                    return func(*args, **kwargs)
            
            return result
        
        return wrapper
    return decorator


class ChunkedRasterProcessor:
    """
    Processor for handling large raster datasets in chunks.
    
    Provides methods for reading, processing, and writing raster data
    in memory-efficient chunks.
    """
    
    def __init__(self, memory_manager: Optional[MemoryManager] = None):
        """
        Initialize chunked raster processor.
        
        Args:
            memory_manager: Memory manager instance. If None, creates default.
        """
        self.memory_manager = memory_manager or MemoryManager()
    
    def process_raster_file(self,
                           input_path: str,
                           output_path: str,
                           processing_func: Callable[[np.ndarray], np.ndarray],
                           chunk_size: Optional[Tuple[int, int]] = None,
                           **rasterio_kwargs) -> Dict[str, Any]:
        """
        Process a raster file in chunks.
        
        Args:
            input_path: Path to input raster file
            output_path: Path to output raster file
            processing_func: Function to apply to each chunk
            chunk_size: Chunk size as (height, width). If None, calculates optimal size.
            **rasterio_kwargs: Additional arguments for rasterio.open
            
        Returns:
            Dictionary with processing statistics
        """
        with rasterio.open(input_path) as src:
            profile = src.profile.copy()
            
            # Update profile for output
            profile.update(rasterio_kwargs)
            
            # Calculate chunk size if not provided
            if chunk_size is None:
                array_shape = (src.height, src.width)
                optimal_shape = self.memory_manager.calculate_optimal_chunk_size(
                    array_shape, src.dtypes[0]
                )
                chunk_size = optimal_shape
            
            chunk_height, chunk_width = chunk_size
            
            # Calculate number of chunks
            n_chunks_y = (src.height + chunk_height - 1) // chunk_height
            n_chunks_x = (src.width + chunk_width - 1) // chunk_width
            total_chunks = n_chunks_y * n_chunks_x
            
            logger.info(f"Processing raster in {total_chunks} chunks "
                       f"({n_chunks_y}x{n_chunks_x}, chunk size: {chunk_height}x{chunk_width})")
            
            with rasterio.open(output_path, 'w', **profile) as dst:
                processed_chunks = 0
                
                for chunk_y in range(n_chunks_y):
                    for chunk_x in range(n_chunks_x):
                        # Calculate chunk bounds
                        y_start = chunk_y * chunk_height
                        y_end = min(y_start + chunk_height, src.height)
                        x_start = chunk_x * chunk_width
                        x_end = min(x_start + chunk_width, src.width)
                        
                        # Create window
                        window = rasterio.windows.Window(
                            x_start, y_start, x_end - x_start, y_end - y_start
                        )
                        
                        # Read chunk
                        chunk_data = src.read(window=window)
                        
                        # Process chunk
                        processed_chunk = processing_func(chunk_data)
                        
                        # Write chunk
                        dst.write(processed_chunk, window=window)
                        
                        processed_chunks += 1
                        
                        if processed_chunks % 10 == 0:
                            logger.debug(f"Processed {processed_chunks}/{total_chunks} chunks")
        
        return {
            "total_chunks": total_chunks,
            "chunk_size": chunk_size,
            "input_path": input_path,
            "output_path": output_path
        }
    
    def read_raster_chunks(self,
                          file_path: str,
                          chunk_size: Optional[Tuple[int, int]] = None) -> Iterator[Tuple[np.ndarray, rasterio.windows.Window]]:
        """
        Read raster file in chunks.
        
        Args:
            file_path: Path to raster file
            chunk_size: Chunk size as (height, width)
            
        Yields:
            Tuples of (chunk_data, window)
        """
        with rasterio.open(file_path) as src:
            if chunk_size is None:
                array_shape = (src.height, src.width)
                optimal_shape = self.memory_manager.calculate_optimal_chunk_size(
                    array_shape, src.dtypes[0]
                )
                chunk_size = optimal_shape
            
            chunk_height, chunk_width = chunk_size
            
            for chunk_y in range(0, src.height, chunk_height):
                for chunk_x in range(0, src.width, chunk_width):
                    # Calculate actual chunk size (handle edge chunks)
                    actual_height = min(chunk_height, src.height - chunk_y)
                    actual_width = min(chunk_width, src.width - chunk_x)
                    
                    # Create window
                    window = rasterio.windows.Window(
                        chunk_x, chunk_y, actual_width, actual_height
                    )
                    
                    # Read chunk
                    chunk_data = src.read(window=window)
                    
                    yield chunk_data, window


def calculate_processing_chunks(data_shape: Tuple[int, ...],
                              target_memory_mb: float = 100,
                              dtype: np.dtype = np.float32) -> List[Tuple[slice, ...]]:
    """
    Calculate optimal chunks for processing a dataset.
    
    Args:
        data_shape: Shape of the data to process
        target_memory_mb: Target memory usage per chunk in MB
        dtype: Data type of the array
        
    Returns:
        List of slice tuples defining each chunk
    """
    memory_manager = MemoryManager()
    
    # Calculate optimal chunk shape
    chunk_shape = memory_manager.calculate_optimal_chunk_size(
        data_shape, dtype
    )
    
    # Generate chunk slices
    chunks = []
    
    def generate_slices(dim_idx: int, current_slices: List[slice]):
        if dim_idx == len(data_shape):
            chunks.append(tuple(current_slices))
            return
        
        dim_size = data_shape[dim_idx]
        chunk_size = chunk_shape[dim_idx]
        
        for start in range(0, dim_size, chunk_size):
            end = min(start + chunk_size, dim_size)
            current_slices.append(slice(start, end))
            generate_slices(dim_idx + 1, current_slices)
            current_slices.pop()
    
    generate_slices(0, [])
    return chunks


def estimate_processing_time(data_size_mb: float,
                           processing_rate_mb_per_sec: float = 10.0) -> float:
    """
    Estimate processing time for a dataset.
    
    Args:
        data_size_mb: Size of data in MB
        processing_rate_mb_per_sec: Processing rate in MB/second
        
    Returns:
        Estimated processing time in seconds
    """
    return data_size_mb / processing_rate_mb_per_sec