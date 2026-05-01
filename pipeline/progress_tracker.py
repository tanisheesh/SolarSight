"""
Progress tracking functionality for pipeline execution.

This module provides progress tracking and status reporting capabilities
for long-running pipeline operations.
"""

import time
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Enumeration of possible task statuses."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class TaskInfo:
    """Information about a pipeline task."""
    name: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    progress: float = 0.0
    error_message: Optional[str] = None
    dependencies: List[str] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
    
    @property
    def duration(self) -> Optional[float]:
        """Calculate task duration in seconds."""
        if self.start_time is None:
            return None
        end_time = self.end_time or time.time()
        return end_time - self.start_time
    
    @property
    def is_complete(self) -> bool:
        """Check if task is complete (success or failure)."""
        return self.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.SKIPPED]


class ProgressTracker:
    """
    Tracks progress of pipeline execution with dependency management.
    
    Provides progress reporting, status tracking, and dependency validation
    for pipeline tasks.
    """
    
    def __init__(self):
        self.tasks: Dict[str, TaskInfo] = {}
        self.progress_callbacks: List[Callable[[Dict[str, TaskInfo]], None]] = []
        self._start_time: Optional[float] = None
        self._end_time: Optional[float] = None
    
    def add_task(self, name: str, description: str, dependencies: List[str] = None) -> None:
        """
        Add a task to the progress tracker.
        
        Args:
            name: Unique task identifier
            description: Human-readable task description
            dependencies: List of task names this task depends on
        """
        if dependencies is None:
            dependencies = []
        
        # Validate dependencies exist
        for dep in dependencies:
            if dep not in self.tasks:
                raise ValueError(f"Dependency '{dep}' not found for task '{name}'")
        
        self.tasks[name] = TaskInfo(
            name=name,
            description=description,
            dependencies=dependencies
        )
        logger.debug(f"Added task '{name}' with dependencies: {dependencies}")
    
    def start_task(self, name: str) -> None:
        """
        Mark a task as started.
        
        Args:
            name: Task identifier
            
        Raises:
            ValueError: If task not found or dependencies not met
        """
        if name not in self.tasks:
            raise ValueError(f"Task '{name}' not found")
        
        task = self.tasks[name]
        
        # Check dependencies are completed
        for dep_name in task.dependencies:
            dep_task = self.tasks[dep_name]
            if dep_task.status != TaskStatus.COMPLETED:
                raise ValueError(
                    f"Cannot start task '{name}': dependency '{dep_name}' "
                    f"is not completed (status: {dep_task.status.value})"
                )
        
        task.status = TaskStatus.RUNNING
        task.start_time = time.time()
        task.progress = 0.0
        
        if self._start_time is None:
            self._start_time = task.start_time
        
        logger.info(f"Started task: {name} - {task.description}")
        self._notify_progress()
    
    def update_progress(self, name: str, progress: float) -> None:
        """
        Update task progress.
        
        Args:
            name: Task identifier
            progress: Progress value between 0.0 and 1.0
        """
        if name not in self.tasks:
            raise ValueError(f"Task '{name}' not found")
        
        progress = max(0.0, min(1.0, progress))
        self.tasks[name].progress = progress
        
        logger.debug(f"Task '{name}' progress: {progress:.1%}")
        self._notify_progress()
    
    def complete_task(self, name: str, success: bool = True, error_message: str = None) -> None:
        """
        Mark a task as completed.
        
        Args:
            name: Task identifier
            success: Whether task completed successfully
            error_message: Error message if task failed
        """
        if name not in self.tasks:
            raise ValueError(f"Task '{name}' not found")
        
        task = self.tasks[name]
        task.end_time = time.time()
        task.progress = 1.0 if success else task.progress
        
        if success:
            task.status = TaskStatus.COMPLETED
            logger.info(f"Completed task: {name} (duration: {task.duration:.1f}s)")
        else:
            task.status = TaskStatus.FAILED
            task.error_message = error_message
            logger.error(f"Failed task: {name} - {error_message}")
        
        self._notify_progress()
    
    def skip_task(self, name: str, reason: str = None) -> None:
        """
        Mark a task as skipped.
        
        Args:
            name: Task identifier
            reason: Reason for skipping
        """
        if name not in self.tasks:
            raise ValueError(f"Task '{name}' not found")
        
        task = self.tasks[name]
        task.status = TaskStatus.SKIPPED
        task.end_time = time.time()
        task.progress = 1.0
        if reason:
            task.error_message = f"Skipped: {reason}"
        
        logger.info(f"Skipped task: {name}" + (f" - {reason}" if reason else ""))
        self._notify_progress()
    
    def get_ready_tasks(self) -> List[str]:
        """
        Get list of tasks that are ready to run (dependencies satisfied).
        
        Returns:
            List of task names ready for execution
        """
        ready_tasks = []
        
        for name, task in self.tasks.items():
            if task.status != TaskStatus.PENDING:
                continue
            
            # Check if all dependencies are completed
            dependencies_met = all(
                self.tasks[dep_name].status == TaskStatus.COMPLETED
                for dep_name in task.dependencies
            )
            
            if dependencies_met:
                ready_tasks.append(name)
        
        return ready_tasks
    
    def get_overall_progress(self) -> float:
        """
        Calculate overall pipeline progress.
        
        Returns:
            Progress value between 0.0 and 1.0
        """
        if not self.tasks:
            return 0.0
        
        total_progress = sum(task.progress for task in self.tasks.values())
        return total_progress / len(self.tasks)
    
    def get_status_summary(self) -> Dict[str, int]:
        """
        Get summary of task statuses.
        
        Returns:
            Dictionary with counts for each status
        """
        summary = {status.value: 0 for status in TaskStatus}
        
        for task in self.tasks.values():
            summary[task.status.value] += 1
        
        return summary
    
    def is_pipeline_complete(self) -> bool:
        """Check if all tasks are complete."""
        return all(task.is_complete for task in self.tasks.values())
    
    def has_failed_tasks(self) -> bool:
        """Check if any tasks have failed."""
        return any(task.status == TaskStatus.FAILED for task in self.tasks.values())
    
    def get_failed_tasks(self) -> List[TaskInfo]:
        """Get list of failed tasks."""
        return [task for task in self.tasks.values() if task.status == TaskStatus.FAILED]
    
    def add_progress_callback(self, callback: Callable[[Dict[str, TaskInfo]], None]) -> None:
        """
        Add a callback function to be called on progress updates.
        
        Args:
            callback: Function that takes task dictionary as argument
        """
        self.progress_callbacks.append(callback)
    
    def _notify_progress(self) -> None:
        """Notify all registered progress callbacks."""
        for callback in self.progress_callbacks:
            try:
                callback(self.tasks.copy())
            except Exception as e:
                logger.warning(f"Progress callback failed: {e}")
    
    def get_execution_summary(self) -> Dict:
        """
        Get comprehensive execution summary.
        
        Returns:
            Dictionary with execution statistics and timing information
        """
        if self._start_time is None:
            return {"status": "not_started"}
        
        current_time = time.time()
        total_duration = (self._end_time or current_time) - self._start_time
        
        return {
            "status": "completed" if self.is_pipeline_complete() else "running",
            "overall_progress": self.get_overall_progress(),
            "total_duration": total_duration,
            "task_summary": self.get_status_summary(),
            "failed_tasks": [task.name for task in self.get_failed_tasks()],
            "total_tasks": len(self.tasks)
        }