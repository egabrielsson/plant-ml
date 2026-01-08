"""
SQLite Database Helper Module for ML Service
"""

import io
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import torch

# Database path - relative to this file's location
DB_PATH = Path(__file__).parent / "ml_data.db"

@contextmanager
def get_connection():
    """
    Context manager for database connections.
    Ensures connections are properly closed after use.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def serialize_tensor(tensor: torch.Tensor) -> bytes:
    """Serialize a PyTorch tensor to bytes for SQLite storage."""
    buffer = io.BytesIO()
    torch.save(tensor, buffer)
    return buffer.getvalue()


def deserialize_tensor(data: bytes) -> torch.Tensor:
    """Deserialize bytes back to a PyTorch tensor."""
    buffer = io.BytesIO(data)
    return torch.load(buffer, map_location='cpu', weights_only=False)

def get_species_mapping() -> Dict[str, str]:
    """
    Load species ID to name mapping from database.
    """
    with get_connection() as conn:
        cursor = conn.execute('SELECT species_id, species_name FROM species')
        return {row['species_id']: row['species_name'] for row in cursor}


def get_species_ids(original_only: bool = False) -> List[str]:
    """
    Get list of all species IDs.
    """
    with get_connection() as conn:
        if original_only:
            cursor = conn.execute(
                'SELECT species_id FROM species WHERE is_original = 1'
            )
        else:
            cursor = conn.execute('SELECT species_id FROM species')
        
        ids = [row['species_id'] for row in cursor]
        return sorted(ids, key=lambda x: int(x))


def add_species(species_id: str, species_name: str, is_original: bool = False) -> bool:
    """
    Add a new species to the database.
    """
    with get_connection() as conn:
        try:
            conn.execute(
                'INSERT INTO species (species_id, species_name, is_original) VALUES (?, ?, ?)',
                (species_id, species_name, is_original)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def get_next_species_id() -> str:
    """Get the next available species ID (max + 1)."""
    with get_connection() as conn:
        cursor = conn.execute('SELECT MAX(CAST(species_id AS INTEGER)) FROM species')
        max_id = cursor.fetchone()[0] or 0
        return str(max_id + 1)


def get_species_count() -> Dict[str, int]:
    """Get count of species by type."""
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN is_original = 1 THEN 1 ELSE 0 END) as original,
                SUM(CASE WHEN is_original = 0 THEN 1 ELSE 0 END) as added
            FROM species
        ''')
        row = cursor.fetchone()
        return {
            'total': row['total'] or 0,
            'original': row['original'] or 0,
            'added': row['added'] or 0
        }

def get_prototypes() -> Tuple[Dict[str, torch.Tensor], Dict[str, float]]:
    """
    Load all prototypes and their thresholds from database.
    Replaces loading from checkpoint files.
    """
    with get_connection() as conn:
        cursor = conn.execute(
            'SELECT species_id, prototype_vector, threshold FROM prototypes'
        )
        
        prototypes = {}
        thresholds = {}
        
        for row in cursor:
            species_id = row['species_id']
            prototypes[species_id] = deserialize_tensor(row['prototype_vector'])
            thresholds[species_id] = row['threshold']
        
        return prototypes, thresholds


def get_active_checkpoint_path() -> Optional[str]:
    """
    Get the checkpoint_path for the currently active model version.
    Returns None if no active model found.
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT checkpoint_path 
            FROM model_versions 
            WHERE is_active = 1 
            LIMIT 1
        ''')
        row = cursor.fetchone()
        return row['checkpoint_path'] if row else None


def add_prototype(species_id: str, prototype: torch.Tensor, threshold: float) -> bool:
    """
    Add or update a prototype for a species.
    """
    with get_connection() as conn:
        conn.execute('''
            INSERT OR REPLACE INTO prototypes (species_id, prototype_vector, threshold, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ''', (species_id, serialize_tensor(prototype), threshold))
        conn.commit()
        return True


def get_prototype_count() -> int:
    """Get total number of prototypes."""
    with get_connection() as conn:
        cursor = conn.execute('SELECT COUNT(*) FROM prototypes')
        return cursor.fetchone()[0]

def update_model_version(
    version_type: str,
    num_fc_classes: Optional[int] = None,
    num_prototypes: Optional[int] = None,
    total_species: Optional[int] = None,
    checkpoint_path: Optional[str] = None
) -> bool:
    """Update model version metadata."""
    with get_connection() as conn:
        updates = []
        values = []
        
        if num_fc_classes is not None:
            updates.append('num_fc_classes = ?')
            values.append(num_fc_classes)
        if num_prototypes is not None:
            updates.append('num_prototypes = ?')
            values.append(num_prototypes)
        if total_species is not None:
            updates.append('total_species = ?')
            values.append(total_species)
        if checkpoint_path is not None:
            updates.append('checkpoint_path = ?')
            values.append(checkpoint_path)
        
        if not updates:
            return False
        
        updates.append('updated_at = CURRENT_TIMESTAMP')
        values.append(version_type)
        
        conn.execute(
            f'UPDATE model_versions SET {", ".join(updates)} WHERE version_type = ?',
            values
        )
        conn.commit()
        return True

def add_training_record(
    species_id: str,
    folder_name: str,
    num_images: int,
    positive_recall: float,
    negative_rejection: float,
    overall_accuracy: float,
    threshold: float,
    base_model: str
) -> int:
    """
    Record a training session for a new species.
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            INSERT INTO training_history (
                species_id, folder_name, num_images, positive_recall,
                negative_rejection, overall_accuracy, threshold, base_model
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (species_id, folder_name, num_images, positive_recall,
              negative_rejection, overall_accuracy, threshold, base_model))
        conn.commit()
        return cursor.lastrowid


def mark_species_accepted(species_id: str) -> bool:
    """Mark a species as accepted (promoted to production)."""
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE training_history 
            SET accepted_at = CURRENT_TIMESTAMP 
            WHERE species_id = ? AND accepted_at IS NULL
        ''', (species_id,))
        conn.commit()
        return cursor.rowcount > 0


def get_database_stats() -> Dict[str, Any]:
    """Get overall database statistics."""
    species_count = get_species_count()
    prototype_count = get_prototype_count()
    
    return {
        'species': species_count,
        'prototypes': prototype_count,
        'database_path': str(DB_PATH),
        'database_exists': DB_PATH.exists()
    }


# Model Functions 

def get_model_checkpoint_path(version_type: str) -> Optional[str]:
    """
    Get the GCS checkpoint path for a model version.
    
    Args:
        version_type: One of 'original', 'accepted', 'experimental'
    
    Returns:
        GCS blob path (e.g., 'models/resnet50_original.tar') or None
    """
    with get_connection() as conn:
        cursor = conn.execute(
            'SELECT checkpoint_path FROM model_versions WHERE version_type = ?',
            (version_type,)
        )
        row = cursor.fetchone()
        if row and row['checkpoint_path']:
            return row['checkpoint_path']
        return None


def set_model_checkpoint_path(version_type: str, checkpoint_path: str) -> bool:
    """
    Set the GCS checkpoint path for a model version.
    
    Args:
        version_type: One of 'original', 'accepted', 'experimental'
        checkpoint_path: GCS blob path (e.g., 'models/resnet50_experimental.tar')
    
    Returns:
        True if updated successfully
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            UPDATE model_versions 
            SET checkpoint_path = ?, updated_at = CURRENT_TIMESTAMP
            WHERE version_type = ?
        ''', (checkpoint_path, version_type))
        conn.commit()
        return cursor.rowcount > 0


def save_model_performance(
    version_type: str,
    accuracy: float,
    precision: float,
    recall: float,
    f1_score: float,
    test_size: int
) -> bool:
    with get_connection() as conn:
        cursor = conn.execute('''
            INSERT OR REPLACE INTO model_performance (
                version_type, accuracy, precision, recall, f1_score, 
                test_size, evaluated_at
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (version_type, accuracy, precision, recall, f1_score, test_size))
        conn.commit()
        return cursor.rowcount > 0


def get_model_performance(version_type: str) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT accuracy, precision, recall, f1_score, test_size, evaluated_at
            FROM model_performance 
            WHERE version_type = ?
        ''', (version_type,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_all_performance_metrics() -> Dict[str, Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT version_type, accuracy, precision, recall, f1_score, 
                   test_size, evaluated_at
            FROM model_performance
            ORDER BY evaluated_at DESC
        ''')
        result = {}
        for row in cursor:
            result[row['version_type']] = {
                'accuracy': row['accuracy'],
                'precision': row['precision'],
                'recall': row['recall'],
                'f1_score': row['f1_score'],
                'test_size': row['test_size'],
                'evaluated_at': row['evaluated_at']
            }
        return result


def update_activation_timestamp(version_type: str) -> bool:
    """Update the last_activated_at timestamp for a model version."""
    with get_connection() as conn:
        # Ensure the column exists first
        try:
            conn.execute('''
                ALTER TABLE model_versions 
                ADD COLUMN last_activated_at TIMESTAMP
            ''')
            conn.commit()
        except sqlite3.OperationalError:
            # Column already exists, which is fine
            pass
        
        cursor = conn.execute('''
            UPDATE model_versions 
            SET last_activated_at = CURRENT_TIMESTAMP
            WHERE version_type = ?
        ''', (version_type,))
        conn.commit()
        return cursor.rowcount > 0


def get_previous_active_model() -> Optional[Dict[str, Any]]:
    """Get the previously activated model based on last_activated_at timestamp."""
    with get_connection() as conn:
        # Ensure the column exists
        try:
            conn.execute('''
                ALTER TABLE model_versions 
                ADD COLUMN last_activated_at TIMESTAMP
            ''')
            conn.commit()
        except sqlite3.OperationalError:
            pass
        
        cursor = conn.execute('''
            SELECT id, version_type, checkpoint_path, last_activated_at
            FROM model_versions
            WHERE is_active = 0 AND last_activated_at IS NOT NULL
            ORDER BY last_activated_at DESC
            LIMIT 1
        ''')
        row = cursor.fetchone()
        return dict(row) if row else None


def checkpoint_exists_in_db(version_type: str) -> Tuple[bool, Optional[str]]:
    """Check if a model version has a valid checkpoint_path set.
    Returns (has_path, checkpoint_path)
    """
    with get_connection() as conn:
        cursor = conn.execute('''
            SELECT checkpoint_path 
            FROM model_versions 
            WHERE version_type = ?
        ''', (version_type,))
        row = cursor.fetchone()
        if row and row['checkpoint_path']:
            return (True, row['checkpoint_path'])
        return (False, None)


if __name__ == "__main__":
    print("Database Helper Module")
    print("=" * 50)
    
    if DB_PATH.exists():
        stats = get_database_stats()
        print(f"Database: {stats['database_path']}")
        print(f"Species: {stats['species']}")
        print(f"Prototypes: {stats['prototypes']}")
    else:
        print(f"Database not found at {DB_PATH}")
        print("Database should be committed to GitLab. Pull the repository to get it.")

