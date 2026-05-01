"""
Memory management functionality for efficient processing of large datasets.

This module provides memory monitoring, chunked processing, and adaptive
memory management capabilities for the solar energy mapping pipeline.
"""

import os
import sys
import gc
import psutil
import numpy as np
from typing import Iterator, Tuple, List, Dict, Any, Optional, Union, Callable
from dataclasses import dataclass
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@dataclass
class MemoryStats:
    """Memory usage statistics."""
    total_gb: float
    available_gb: float
    used_gb: float
    percent_used: float
    process_memory_gb: float


@dataclass
class ChunkInfo:
    """Information about a data chunk."""
    chunk_id: int
    start_indices: Tuple[int, ...]
    end_indices: Tuple[int, ...]
    shape: Tuple[int, ...]
    size_mb: float


class MemoryManager:
    """
    Manages memory usage and provides chunked processing capabilities.
    
    Monitors system memory, implements adaptive chunk sizing, and provides
    utilities for processing large datasets efficiently.
    """
    
    def __init__(self, memory_limit_gb: Optional[float] = None):
        """
        Initialize memory manager.
        
        Args:
            memory_limit_gb: Maximum memory to use in GB. If None, uses 80% of available memory.
        """
        self.system_memory_gb = psutil.virtual_memory().total / (1024**3)
        
        if memory_limit_gb is None:
            # Use 80% of available memory by default
            self.memory_limit_gb = self.system_memory_gb * 0.8
        else:
            self.memory_limit_gb = min(memory_limit_gb, self.system_memory_gb * 0.9)
        
        self.chunk_size_mb = 100  # Default chunk size in MB
        self.min_chunk_size_mb = 10
        self.max_chunk_size_mb = 1000
        
        logger.info(f"Memory manager initialized: {self.memory_limit_gb:.1f}GB limit "
                   f"({self.system_memory_gb:.1f}GB total system memory)")
    
    def get_memory_stats(self) -> MemoryStats:
        """
        Get current memory usage statistics.
        
        Returns:
            MemoryStats object with current memory information
        """
        vm = psutil.virtual_memory()
        process = psutil.Process()
        
        return MemoryStats(
            total_gb=vm.total / (1024**3),
            available_gb=vm.available / (1024**3),
            used_gb=vm.used / (1024**3),
            percent_used=vm.percent,
            process_memory_gb=process.memory_info().rss / (1024**3)
        )
    
    def set_memory_limit(self, limit_gb: float) -> None:
        """
        Set memory limit for processing.
        
        Args:
            limit_gb: Memory limit in GB
        """
        self.memory_limit_gb = min(limit_gb, self.system_memory_gb * 0.9)
        logger.info(f"Memory limit set to {self.memory_limit_gb:.1f}GB")
    
    def check_memory_usage(self, warn_threshold: float = 0.8) -> bool:
        """
        Check if memory usage is within acceptable limits.
        
        Args:
            warn_threshold: Warning threshold as fraction of memory limit
            
        Returns:
            True if memory usage is acceptable, False otherwise
        """
        stats = self.get_memory_stats()
        
        if stats.process_memory_gb > self.memory_limit_gb:
            logger.warning(f"Process memory usage ({stats.process_memory_gb:.1f}GB) "
                          f"exceeds limit ({self.memory_limit_gb:.1f}GB)")
            return False
        
        if stats.process_memory_gb > self.memory_limit_gb * warn_threshold:
            logger.warning(f"Process memory usage ({stats.process_memory_gb:.1f}GB) "
                          f"approaching limit ({self.memory_limit_gb:.1f}GB)")
        
        return True
    
    def estimate_array_memory(self, shape: Tuple[int, ...], dtype: Union[str, np.dtype] = np.float32) -> float:
        """
        Estimate memory usage of a numpy array.
        
        Args:
            shape: Array shape
            dtype: Array data type
            
        Returns:
            Estimated memory usage in MB
        """
        if isinstance(dtype, str):
            dtype = np.dtype(dtype)
        elif not isinstance(dtype, np.dtype):
            dtype = np.dtype(dtype)
        
        total_elements = np.prod(shape)
        bytes_per_element = dtype.itemsize
        total_bytes = total_elements * bytes_per_element
        
        return total_bytes / (1024**2)  # Convert to MB
    
    def calculate_optimal_chunk_size(self, 
                                   array_shape: Tuple[int, ...], 
                                   dtype: Union[str, np.dtype] = np.float32,
                                   memory_fraction: float = 0.3) -> Tuple[int, ...]:
        """
        Calculate optimal chunk size for processing an array.
        
        Args:
            array_shape: Shape of the array to process
            dtype: Array data type
            memory_fraction: Fraction of available memory to use for chunks
            
        Returns:
            Optimal chunk shape
        """
        if isinstance(dtype, str):
            dtype = np.dtype(dtype)
        elif not isinstance(dtype, np.dtype):
            dtype = np.dtype(dtype)
        
        # Calculate available memory for chunks
        stats = self.get_memory_stats()
        available_memory_gb = min(
            stats.available_gb * 0.8,  # Use 80% of available system memory
            self.memory_limit_gb - stats.process_memory_gb  # Respect process limit
        )
        
        target_chunk_memory_mb = available_memory_gb * 1024 * memory_fraction
        target_chunk_memory_mb = max(self.min_chunk_size_mb, 
                                   min(target_chunk_memory_mb, self.max_chunk_size_mb))
        
        # Calculate chunk dimensions
        bytes_per_element = dtype.itemsize
        target_elements = int(target_chunk_memory_mb * 1024**2 / bytes_per_element)
        
        # For 3D arrays (time, lat, lon), chunk along spatial dimensions first
        if len(array_shape) == 3:
            time_dim, lat_dim, lon_dim = array_shape
            
            # Try to keep full time series if possible
            spatial_elements = lat_dim * lon_dim
            if spatial_elements <= target_elements:
                # Can fit full spatial extent
                chunk_shape = (time_dim, lat_dim, lon_dim)
            else:
                # Need to chunk spatially
                chunk_spatial_elements = target_elements // time_dim
                chunk_spatial_elements = max(1, chunk_spatial_elements)
                
                # Calculate spatial chunk dimensions (prefer square chunks)
                chunk_size = int(np.sqrt(chunk_spatial_elements))
                chunk_lat = min(chunk_size, lat_dim)
                chunk_lon = min(chunk_spatial_elements // chunk_lat, lon_dim)
                
                chunk_shape = (time_dim, chunk_lat, chunk_lon)
        
        # For 2D arrays (lat, lon)
        elif len(array_shape) == 2:
            lat_dim, lon_dim = array_shape
            
            if lat_dim * lon_dim <= target_elements:
                chunk_shape = array_shape
            else:
                # Calculate chunk dimensions (prefer square chunks)
                chunk_size = int(np.sqrt(target_elements))
                chunk_lat = min(chunk_size, lat_dim)
                chunk_lon = min(target_elements // chunk_lat, lon_dim)
                
                chunk_shape = (chunk_lat, chunk_lon)
        
        else:
            # For other dimensions, use simple approach
            total_elements = np.prod(array_shape)
            if total_elements <= target_elements:
                chunk_shape = array_shape
            else:
                # Scale down proportionally
                scale_factor = (target_elements / total_elements) ** (1.0 / len(array_shape))
                chunk_shape = tuple(max(1, int(dim * scale_factor)) for dim in array_shape)
        
        logger.debug(f"Calculated chunk shape {chunk_shape} for array shape {array_shape} "
                    f"(target memory: {target_chunk_memory_mb:.1f}MB)")
        
        return chunk_shape
    
    def generate_chunks(self, 
                       array_shape: Tuple[int, ...], 
                       chunk_shape: Optional[Tuple[int, ...]] = None,
                       dtype: Union[str, np.dtype] = np.float32) -> Iterator[ChunkInfo]:
        """
        Generate chunk information for processing an array.
        
        Args:
            array_shape: Shape of the array to chunk
            chunk_shape: Desired chunk shape. If None, calculates optimal size.
            dtype: Array data type for memory estimation
            
        Yields:
            ChunkInfo objects describing each chunk
        """
        if chunk_shape is None:
            chunk_shape = self.calculate_optimal_chunk_size(array_shape, dtype)
        
        # Ensure chunk shape doesn't exceed array shape
        chunk_shape = tuple(min(c, a) for c, a in zip(chunk_shape, array_shape))
        
        # Generate chunk indices
        chunk_id = 0
        
        def generate_indices(dim_idx: int, current_start: List[int], current_end: List[int]):
            nonlocal chunk_id
            
            if dim_idx == len(array_shape):
                # Create chunk info
                start_indices = tuple(current_start)
                end_indices = tuple(current_end)
                actual_shape = tuple(e - s for s, e in zip(start_indices, end_indices))
                
                size_mb = self.estimate_array_memory(actual_shape, dtype)
                
                yield ChunkInfo(
                    chunk_id=chunk_id,
                    start_indices=start_indices,
                    end_indices=end_indices,
                    shape=actual_shape,
                    size_mb=size_mb
                )
                chunk_id += 1
                return
            
            # Generate chunks for current dimension
            dim_size = array_shape[dim_idx]
            chunk_size = chunk_shape[dim_idx]
            
            for start in range(0, dim_size, chunk_size):
                end = min(start + chunk_size, dim_size)
                current_start.append(start)
                current_end.append(end)
                
                yield from generate_indices(dim_idx + 1, current_start, current_end)
                
                current_start.pop()
                current_end.pop()
        
        yield from generate_indices(0, [], [])
    
    def process_array_in_chunks(self,
                               array: np.ndarray,
                               processing_func: Callable[[np.ndarray], np.ndarray],
                               output_shape: Optional[Tuple[int, ...]] = None,
                               output_dtype: Optional[Union[str, np.dtype]] = None,
                               chunk_shape: Optional[Tuple[int, ...]] = None,
                               progress_callback: Optional[Callable[[int, int], None]] = None) -> np.ndarray:
        """
        Process a large array in chunks to manage memory usage.
        
        Args:
            array: Input array to process
            processing_func: Function to apply to each chunk
            output_shape: Shape of output array. If None, assumes same as input.
            output_dtype: Data type of output array. If None, infers from processing_func.
            chunk_shape: Desired chunk shape. If None, calculates optimal size.
            progress_callback: Optional callback function for progress updates
            
        Returns:
            Processed array
        """
        if output_shape is None:
            output_shape = array.shape
        
        if output_dtype is None:
            output_dtype = array.dtype
        
        # Initialize output array
        output_array = np.empty(output_shape, dtype=output_dtype)
        
        # Generate chunks
        chunks = list(self.generate_chunks(array.shape, chunk_shape, array.dtype))
        total_chunks = len(chunks)
        
        logger.info(f"Processing array in {total_chunks} chunks")
        
        for i, chunk_info in enumerate(chunks):
            # Extract chunk from input array
            slices = tuple(slice(s, e) for s, e in zip(chunk_info.start_indices, chunk_info.end_indices))
            chunk_data = array[slices]
            
            # Process chunk
            processed_chunk = processing_func(chunk_data)
            
            # Store result in output array
            output_slices = tuple(slice(s, e) for s, e in zip(chunk_info.start_indices, chunk_info.end_indices))
            output_array[output_slices] = processed_chunk
            
            # Update progress
            if progress_callback:
                progress_callback(i + 1, total_chunks)
            
            # Check memory usage
            if not self.check_memory_usage():
                logger.warning("High memory usage detected, forcing garbage collection")
                gc.collect()
            
            if (i + 1) % 10 == 0:
                logger.debug(f"Processed {i + 1}/{total_chunks} chunks")
        
        logger.info(f"Completed processing {total_chunks} chunks")
        return output_array
    
    @contextmanager
    def memory_monitor(self, operation_name: str = "operation"):
        """
        Context manager for monitoring memory usage during operations.
        
        Args:
            operation_name: Name of the operation being monitored
        """
        start_stats = self.get_memory_stats()
        logger.debug(f"Starting {operation_name} - Memory: {start_stats.process_memory_gb:.1f}GB")
        
        try:
            yield
        finally:
            end_stats = self.get_memory_stats()
            memory_delta = end_stats.process_memory_gb - start_stats.process_memory_gb
            
            logger.debug(f"Completed {operation_name} - Memory: {end_stats.process_memory_gb:.1f}GB "
                        f"(delta: {memory_delta:+.1f}GB)")
            
            if memory_delta > 0.5:  # Significant memory increase
                logger.info(f"Operation '{operation_name}' increased memory usage by {memory_delta:.1f}GB")
    
    def optimize_array_dtype(self, array: np.ndarray, preserve_precision: bool = True) -> np.ndarray:
        """
        Optimize array data type to reduce memory usage.
        
        Args:
            array: Input array
            preserve_precision: Whether to preserve floating point precision
            
        Returns:
            Array with optimized data type
        """
        original_dtype = array.dtype
        original_size_mb = array.nbytes / (1024**2)
        
        # For integer arrays
        if np.issubdtype(original_dtype, np.integer):
            min_val, max_val = array.min(), array.max()
            
            # Find smallest integer type that can hold the data
            for dtype in [np.int8, np.int16, np.int32, np.int64]:
                info = np.iinfo(dtype)
                if info.min <= min_val and max_val <= info.max:
                    optimized_array = array.astype(dtype)
                    break
            else:
                optimized_array = array  # Keep original if no suitable type found
        
        # For floating point arrays
        elif np.issubdtype(original_dtype, np.floating):
            if preserve_precision and original_dtype == np.float64:
                # Only downgrade if values can be represented accurately in float32
                test_array = array.astype(np.float32)
                if np.allclose(array, test_array, rtol=1e-6):
                    optimized_array = test_array
                else:
                    optimized_array = array
            elif not preserve_precision:
                optimized_array = array.astype(np.float32)
            else:
                optimized_array = array
        
        else:
            optimized_array = array
        
        new_size_mb = optimized_array.nbytes / (1024**2)
        savings_mb = original_size_mb - new_size_mb
        
        if savings_mb > 1.0:  # Only log if significant savings
            logger.info(f"Optimized array dtype: {original_dtype} -> {optimized_array.dtype} "
                       f"(saved {savings_mb:.1f}MB)")
        
        return optimized_array
    
    def clear_memory_cache(self) -> None:
        """Force garbage collection and clear memory caches."""
        logger.debug("Clearing memory cache")
        gc.collect()
        
        # Clear numpy memory pool if available
        try:
            import numpy as np
            if hasattr(np, 'clear_cache'):
                np.clear_cache()
        except:
            pass
    
    def get_memory_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive memory usage report.
        
        Returns:
            Dictionary with memory usage information
        """
        stats = self.get_memory_stats()
        
        return {
            "system_memory": {
                "total_gb": stats.total_gb,
                "available_gb": stats.available_gb,
                "used_gb": stats.used_gb,
                "percent_used": stats.percent_used
            },
            "process_memory": {
                "current_gb": stats.process_memory_gb,
                "limit_gb": self.memory_limit_gb,
                "percent_of_limit": (stats.process_memory_gb / self.memory_limit_gb) * 100
            },
            "chunk_settings": {
                "default_chunk_size_mb": self.chunk_size_mb,
                "min_chunk_size_mb": self.min_chunk_size_mb,
                "max_chunk_size_mb": self.max_chunk_size_mb
            }
        }