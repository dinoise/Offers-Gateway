"""
Oferta Model

Modelo de ofertas de crédito para motocicletas.
Gestiona todo el ciclo de vida de una oferta desde la creación hasta el fondeo.
"""

from datetime import datetime, date
from decimal import Decimal

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    DECIMAL,
    BigInteger,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Oferta(Base):
    """
    Modelo de Oferta de crédito.

    Gestiona ofertas de financiamiento para motocicletas, incluyendo:
    - Información del solicitante (persona, promotor)
    - Análisis de crédito (buró, score, capacidad de pago)
    - Detalles del financiamiento (monto, plazo, tasa)
    - Documentación requerida (INE, voucher)
    - Estado y seguimiento de la oferta

    Attributes:
        id_oferta: ID único de la oferta (PK)
        id_unykoo: Identificador externo de Unykoo
        bc_score: Score del buró de crédito
        ingreso_mensual: Ingreso mensual calculado/validado
        respuesta_buro: Respuesta textual de la consulta al buró
        semanas: Plazo del crédito en semanas
        oferta: Monto de la oferta aprobada
        ingreso_mensual_declarado: Ingreso declarado por el solicitante
        enganche_declarado: Enganche declarado por el solicitante
        numero_promotor: Número/ID del promotor que origina la oferta
        modelo_moto: Modelo de la motocicleta
        marca_moto: Marca de la motocicleta
        precio_moto: Precio total de la motocicleta
        enganche: Enganche calculado/aprobado
        archivo_ine_frente: Path del archivo de INE (frente)
        archivo_ine_reverso: Path del archivo de INE (reverso)
        archivo_voucher: Path del archivo de comprobante de ingresos
        estatus: Estado actual de la oferta
        fecha_hora: Fecha y hora de creación de la oferta
        fecha_buro: Fecha de consulta al buró de crédito
        fk_persona: FK a tabla persona
        capacidad_pago: Capacidad de pago (porcentaje o categoría)
        capacidad_calculada: Capacidad de pago calculada (monto)
        fecha_vigencia: Fecha hasta la cual es válida la oferta
        monto_financiar: Monto total a financiar
        etapa: Etapa actual del proceso
        fk_usuario_creacion: FK al usuario que creó la oferta
        referencia_stp: Referencia del Sistema de Transferencias y Pagos
        fecha_apertura: Fecha de apertura del crédito
        fecha_primer_pago: Fecha del primer pago programado
        tipo_fondeo: Tipo de fondeo (interno, externo, mixto, etc.)
        razon_social: Razón social (para personas morales)
        tasa_interes: Tasa de interés anual
        cat: Costo Anual Total
        fk_buro: FK a tabla persona_buro
        fk_quash: FK a tabla persona_quash
        pf_s2: Flag o puntaje de PF (Persona Física) Stage 2
        fondeo: ID o flag de fondeo
        idFlujo: ID del flujo de proceso
        fk_circulo: FK a tabla círculo (círculos de ahorro)
        numero_credito: Número de crédito asignado
        numero_credito_BORRAR: Campo legacy para migración
    """

    __tablename__ = "oferta"

    # Primary Key
    id_oferta = Column(Integer, primary_key=True, autoincrement=True, index=True)

    # Identificadores externos
    id_unykoo = Column(String(45), index=True, comment="ID externo de Unykoo")

    # Análisis de crédito
    bc_score = Column(Integer, comment="Score del buró de crédito")
    ingreso_mensual = Column(
        DECIMAL(10, 2), comment="Ingreso mensual calculado/validado"
    )
    respuesta_buro = Column(
        String(200), comment="Respuesta textual de la consulta al buró"
    )
    capacidad_pago = Column(Integer, comment="Capacidad de pago (porcentaje)")
    capacidad_calculada = Column(
        DECIMAL(10, 2), comment="Capacidad de pago calculada (monto)"
    )

    # Información del solicitante
    ingreso_mensual_declarado = Column(
        DECIMAL(10, 2), comment="Ingreso mensual declarado por el solicitante"
    )
    enganche_declarado = Column(
        DECIMAL(10, 2), comment="Enganche declarado por el solicitante"
    )
    numero_promotor = Column(
        String(45), index=True, comment="Número del promotor que origina"
    )

    # Detalles de la motocicleta
    modelo_moto = Column(String(600), comment="Modelo de la motocicleta")
    marca_moto = Column(String(250), index=True, comment="Marca de la motocicleta")
    precio_moto = Column(DECIMAL(10, 2), comment="Precio total de la motocicleta")

    # Financiamiento
    semanas = Column(Integer, comment="Plazo del crédito en semanas")
    oferta = Column(DECIMAL(10, 2), comment="Monto de la oferta aprobada")
    enganche = Column(DECIMAL(10, 2), comment="Enganche calculado/aprobado")
    monto_financiar = Column(DECIMAL(10, 2), comment="Monto total a financiar")
    tasa_interes = Column(DECIMAL(10, 2), comment="Tasa de interés anual")
    cat = Column(DECIMAL(10, 2), comment="Costo Anual Total")

    # Documentación
    archivo_ine_frente = Column(
        String(100), comment="Path del archivo de INE (frente)"
    )
    archivo_ine_reverso = Column(
        String(100), comment="Path del archivo de INE (reverso)"
    )
    archivo_voucher = Column(
        String(100), comment="Path del comprobante de ingresos"
    )

    # Estado y seguimiento
    estatus = Column(String(45), index=True, comment="Estado actual de la oferta")
    etapa = Column(String(100), index=True, comment="Etapa actual del proceso")

    # Fechas
    fecha_hora = Column(
        DateTime, default=datetime.utcnow, comment="Fecha y hora de creación"
    )
    fecha_buro = Column(DateTime, comment="Fecha de consulta al buró")
    fecha_vigencia = Column(Date, comment="Fecha de vigencia de la oferta")
    fecha_apertura = Column(Date, comment="Fecha de apertura del crédito")
    fecha_primer_pago = Column(Date, comment="Fecha del primer pago programado")

    # Foreign Keys (relaciones con otras tablas)
    fk_persona = Column(
        BigInteger,
        ForeignKey("persona.id_persona", name="fk_persona_oferta"),
        index=True,
        comment="FK a tabla persona",
    )
    fk_usuario_creacion = Column(
        Integer,
        ForeignKey("usuario.pk_usuario", name="fk_usuario_creacion"),
        index=True,
        comment="FK al usuario que creó la oferta",
    )
    fk_buro = Column(
        Integer,
        ForeignKey("persona_buro.pk_buro", name="oferta_ibfk_1"),
        index=True,
        comment="FK a tabla persona_buro",
    )
    fk_quash = Column(
        Integer,
        ForeignKey("persona_quash.id_persona_quash", name="oferta_ibfk_2"),
        index=True,
        comment="FK a tabla persona_quash",
    )
    fk_circulo = Column(BigInteger, comment="FK a tabla círculo")

    # Fondeo y procesamiento
    referencia_stp = Column(
        String(100), comment="Referencia del Sistema de Transferencias y Pagos"
    )
    tipo_fondeo = Column(String(100), comment="Tipo de fondeo (interno/externo/mixto)")
    razon_social = Column(String(300), comment="Razón social (personas morales)")
    pf_s2 = Column(Integer, comment="Flag/puntaje de PF Stage 2")
    fondeo = Column(Integer, comment="ID o flag de fondeo")
    idFlujo = Column(Integer, comment="ID del flujo de proceso")
    numero_credito = Column(Integer, index=True, comment="Número de crédito asignado")

    # Campo legacy (para migración)
    numero_credito_BORRAR = Column(Integer, comment="Campo legacy - pendiente eliminar")

    # Relationships (opcional - definir cuando existan los modelos relacionados)
    # persona = relationship("Persona", back_populates="ofertas")
    # usuario_creacion = relationship("Usuario", back_populates="ofertas_creadas")
    # buro = relationship("PersonaBuro", back_populates="ofertas")
    # quash = relationship("PersonaQuash", back_populates="ofertas")

    def __repr__(self) -> str:
        """String representation."""
        return (
            f"<Oferta(id={self.id_oferta}, "
            f"persona_id={self.fk_persona}, "
            f"estatus='{self.estatus}', "
            f"oferta={self.oferta})>"
        )

    def to_dict(self) -> dict:
        """
        Convert model to dictionary.

        Returns:
            dict: Dictionary representation of the offer
        """
        return {
            "id_oferta": self.id_oferta,
            "id_unykoo": self.id_unykoo,
            "bc_score": self.bc_score,
            "ingreso_mensual": float(self.ingreso_mensual) if self.ingreso_mensual else None,
            "respuesta_buro": self.respuesta_buro,
            "semanas": self.semanas,
            "oferta": float(self.oferta) if self.oferta else None,
            "ingreso_mensual_declarado": float(self.ingreso_mensual_declarado) if self.ingreso_mensual_declarado else None,
            "enganche_declarado": float(self.enganche_declarado) if self.enganche_declarado else None,
            "numero_promotor": self.numero_promotor,
            "modelo_moto": self.modelo_moto,
            "marca_moto": self.marca_moto,
            "precio_moto": float(self.precio_moto) if self.precio_moto else None,
            "enganche": float(self.enganche) if self.enganche else None,
            "archivo_ine_frente": self.archivo_ine_frente,
            "archivo_ine_reverso": self.archivo_ine_reverso,
            "archivo_voucher": self.archivo_voucher,
            "estatus": self.estatus,
            "fecha_hora": self.fecha_hora.isoformat() if self.fecha_hora else None,
            "fecha_buro": self.fecha_buro.isoformat() if self.fecha_buro else None,
            "fk_persona": self.fk_persona,
            "capacidad_pago": self.capacidad_pago,
            "capacidad_calculada": float(self.capacidad_calculada) if self.capacidad_calculada else None,
            "fecha_vigencia": self.fecha_vigencia.isoformat() if self.fecha_vigencia else None,
            "monto_financiar": float(self.monto_financiar) if self.monto_financiar else None,
            "etapa": self.etapa,
            "fk_usuario_creacion": self.fk_usuario_creacion,
            "referencia_stp": self.referencia_stp,
            "fecha_apertura": self.fecha_apertura.isoformat() if self.fecha_apertura else None,
            "fecha_primer_pago": self.fecha_primer_pago.isoformat() if self.fecha_primer_pago else None,
            "tipo_fondeo": self.tipo_fondeo,
            "razon_social": self.razon_social,
            "tasa_interes": float(self.tasa_interes) if self.tasa_interes else None,
            "cat": float(self.cat) if self.cat else None,
            "fk_buro": self.fk_buro,
            "fk_quash": self.fk_quash,
            "pf_s2": self.pf_s2,
            "fondeo": self.fondeo,
            "idFlujo": self.idFlujo,
            "fk_circulo": self.fk_circulo,
            "numero_credito": self.numero_credito,
        }


# Indexes adicionales (opcionales - ya están definidos en las columnas)
# Index('idx_oferta_estatus', Oferta.estatus)
# Index('idx_oferta_etapa', Oferta.etapa)
# Index('idx_oferta_marca', Oferta.marca_moto)
# Index('idx_oferta_numero_credito', Oferta.numero_credito)
