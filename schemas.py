from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


# 1) D'abord la ligne de commande (utilisée par PurchaseOrder juste en dessous)
class OrderLine(BaseModel):
    """Une ligne du bon de commande."""
    reference: Optional[str] = None          # Optional : le champ peut être absent (None)
    description: str                         # obligatoire : pas de ligne sans désignation
    quantity: float = Field(gt=0)            # gt=0 : la quantité doit être supérieure à 0
    unit: Optional[str] = None               # unité : "m²", "m", "pièce", "kg"... ou None si absente
    unit_price: Optional[float] = Field(default=None, ge=0)  # ge=0 : pas de prix négatif
    line_total: Optional[float] = Field(default=None, ge=0)


# 2) Ensuite le bon de commande complet, qui contient une liste de OrderLine
class PurchaseOrder(BaseModel):
    """Le bon de commande complet."""
    customer_name: str
    order_number: str
    order_date: Optional[date] = None        # Pydantic convertit "2026-11-18" en vraie date
    requested_delivery_date: Optional[date] = None
    lines: list[OrderLine] = Field(min_length=1)  # au moins une ligne
    total_excl_tax: Optional[float] = Field(default=None, ge=0)         # gt=0 : la quantité doit être supérieure à 0             # unité : "m²", "m", "pièce", "kg"... ou None si absente

    def check_amounts(self):
        """Contrôles métier : renvoie la liste des incohérences détectées."""
        warnings = []
        for i, line in enumerate(self.lines, start=1):
            if line.unit_price is not None and line.line_total is not None:
                expected = round(line.quantity * line.unit_price, 2)
                # On tolère 1 centime d'écart (arrondis)
                if abs(expected - line.line_total) > 0.01:
                    warnings.append(
                        f"Ligne {i} : {line.quantity} x {line.unit_price} = {expected}, "
                        f"mais le montant lu est {line.line_total}"
                    )
        if self.total_excl_tax is not None:
            total_lines = round(sum(l.line_total or 0 for l in self.lines), 2)
            if abs(total_lines - self.total_excl_tax) > 0.01:
                warnings.append(
                    f"Somme des lignes = {total_lines}, mais le total HT lu est {self.total_excl_tax}"
                )
        return warnings