"""
Sistema Integral de Gestión para Software FJ (POO Avanzada y Manejo Robust de Excepciones)
========================================================================================
Empresa: Software FJ
Servicios: Reservas de salas, Alquiler de equipos, Asesorías especializadas
Principios: Abstracción, Herencia, Polimorfismo, Encapsulación, Excepciones Avanzadas, Logging.
"""

import logging
import re
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum, auto
from typing import List, Dict, Optional, Any

# ==============================================================================
# 1. CONFIGURACIÓN DEL SISTEMA DE LOGS Y ARCHIVOS
# ==============================================================================
LOG_FILE = "/workspace/scratch/software_fj.log"

logging.basicConfig(
    filename=LOG_FILE,
    filemode='a',
    format='%(asctime)s [%(levelname)s] [%(name)s]: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.INFO
)

logger = logging.getLogger("SoftwareFJ")

# ==============================================================================
# 2. JERARQUÍA DE EXCEPCIONES PERSONALIZADAS
# ==============================================================================
class SoftwareFJError(Exception):
    """Excepción base para todas las anomalías del sistema Software FJ."""
    def __init__(self, mensaje: str, codigo_error: str = "ERR_GENERAL"):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.codigo_error = codigo_error
        self.timestamp = datetime.now()

    def __str__(self):
        return f"[{self.codigo_error}] {self.mensaje}"


class ClienteInvalidoError(SoftwareFJError):
    """Lanzada cuando los datos del cliente violan las reglas de validación."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_CLIENTE_INVALIDO")


class ServicioNoDisponibleError(SoftwareFJError):
    """Lanzada cuando se intenta reservar o utilizar un servicio inactivo o agotado."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_SERVICIO_NO_DISPONIBLE")


class ReservaInvalidaError(SoftwareFJError):
    """Lanzada cuando los parámetros de la reserva no cumplen con la lógica de negocio."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_RESERVA_INVALIDA")


class ParametroFaltanteError(SoftwareFJError):
    """Lanzada cuando falta un argumento obligatorio para la inicialización o cálculo."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_PARAMETRO_FALTANTE")


class CalculoInconsistenteError(SoftwareFJError):
    """Lanzada cuando las tarifas, descuentos u operaciones numéricas arrojan inconsistencias."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_CALCULO_INCONSISTENTE")


class OperacionNoPermitidaError(SoftwareFJError):
    """Lanzada cuando se intenta una transición de estado o acción ilegal sobre una entidad."""
    def __init__(self, mensaje: str):
        super().__init__(mensaje, codigo_error="ERR_OPERACION_NO_PERMITIDA")


# ==============================================================================
# 3. ENUMERACIONES Y CLASES ABSTRACTAS DE INFRAESTRUCTURA
# ==============================================================================
class EstadoReserva(Enum):
    PENDIENTE = auto()
    CONFIRMADA = auto()
    PROCESADA = auto()
    CANCELADA = auto()


class EntidadBase(ABC):
    """
    Clase Abstracta Base que representa cualquier entidad identificable en el sistema.
    Demuestra el principio de Abstracción.
    """
    _contador_id = 1000

    def __init__(self, nombre: str):
        EntidadBase._contador_id += 1
        self._id = f"ENT-{EntidadBase._contador_id}"
        self._nombre = nombre
        self._fecha_creacion = datetime.now()

    @property
    def id(self) -> str:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str):
        if not valor or not valor.strip():
            raise ParametroFaltanteError("El nombre de la entidad no puede estar vacío.")
        self._nombre = valor.strip()

    @abstractmethod
    def obtener_resumen(self) -> str:
        """Método abstracto para obligar a cada subclase a dar su representación."""
        pass


# ==============================================================================
# 4. ENCAPSULACIÓN Y VALIDACIONES: CLASE CLIENTE
# ==============================================================================
class Cliente(EntidadBase):
    """
    Representa un cliente de Software FJ.
    Implementa Encapsulación estricta mediante atributos privados y propiedades validantes.
    """
    _patron_email = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")
    _patron_telefono = re.compile(r"^\+?\d{7,15}$")

    def __init__(self, nombre: str, email: str, telefono: str, identificacion: str):
        super().__init__(nombre)
        self._email = None
        self._telefono = None
        self._identificacion = None

        # Asignación vía setters para ejecutar las validaciones
        self.email = email
        self.telefono = telefono
        self.identificacion = identificacion
        self._historial_reservas_ids: List[str] = []

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, valor: str):
        if not valor or not self._patron_email.match(valor.strip()):
            raise ClienteInvalidoError(f"El correo electrónico '{valor}' no tiene un formato válido (ej. usuario@dominio.com).")
        self._email = valor.strip().lower()

    @property
    def telefono(self) -> str:
        return self._telefono

    @telefono.setter
    def telefono(self, valor: str):
        if not valor or not self._patron_telefono.match(valor.strip()):
            raise ClienteInvalidoError(f"El teléfono '{valor}' es inválido. Debe contener entre 7 y 15 dígitos.")
        self._telefono = valor.strip()

    @property
    def identificacion(self) -> str:
        return self._identificacion

    @identificacion.setter
    def identificacion(self, valor: str):
        if not valor or len(valor.strip()) < 4:
            raise ClienteInvalidoError("La identificación del cliente debe tener al menos 4 caracteres.")
        self._identificacion = valor.strip()

    def agregar_reserva_al_historial(self, reserva_id: str):
        self._historial_reservas_ids.append(reserva_id)

    def obtener_resumen(self) -> str:
        return f"Cliente [{self._id}] {self._nombre} | Doc: {self._identificacion} | Email: {self._email} | Tel: {self._telefono}"


# ==============================================================================
# 5. POLIMORFISMO Y HERENCIA: JERARQUÍA DE SERVICIOS
# ==============================================================================
class Servicio(EntidadBase, ABC):
    """
    Clase abstracta para todos los servicios ofrecidos por Software FJ.
    Define el contrato polimórfico.
    """
    def __init__(self, nombre: str, tarifa_base: float):
        super().__init__(nombre)
        if tarifa_base <= 0:
            raise CalculoInconsistenteError("La tarifa base del servicio debe ser estrictamente mayor a 0.")
        self._tarifa_base = tarifa_base
        self._disponible = True

    @property
    def tarifa_base(self) -> float:
        return self._tarifa_base

    @property
    def disponible(self) -> bool:
        return self._disponible

    @disponible.setter
    def disponible(self, estado: bool):
        self._disponible = bool(estado)

    @abstractmethod
    def calcular_costo(self, duracion: float, **kwargs) -> float:
        """Calcula el costo total del servicio ajustado según parámetros opcionales."""
        pass

    @abstractmethod
    def describir_servicio(self) -> str:
        """Devuelve una descripción detallada de las características del servicio."""
        pass

    @abstractmethod
    def validar_parametros(self, duracion: float, **kwargs) -> bool:
        """Valida que la duración y parámetros adicionales sean válidos para este tipo de servicio."""
        pass


class ServicioReservaSala(Servicio):
    """
    Servicio especializado de Reserva de Salas de Conferencia o Trabajo.
    """
    def __init__(self, nombre: str, tarifa_base_por_hora: float, capacidad_personas: int, incluye_proyector: bool = True):
        super().__init__(nombre, tarifa_base_por_hora)
        if capacidad_personas <= 0:
            raise ParametroFaltanteError("La capacidad de la sala debe ser de al menos 1 persona.")
        self._capacidad = capacidad_personas
        self._incluye_proyector = incluye_proyector

    def validar_parametros(self, duracion: float, **kwargs) -> bool:
        if duracion <= 0 or duracion > 24:
            raise ReservaInvalidaError(f"La duración de reserva de sala ({duracion} hrs) debe estar entre 0.5 y 24 horas.")
        personas = kwargs.get("personas", 1)
        if personas > self._capacidad:
            raise ReservaInvalidaError(f"El número de asistentes ({personas}) excede la capacidad máxima de la sala ({self._capacidad}).")
        return True

    def calcular_costo(self, duracion: float, **kwargs) -> float:
        """
        Sobrescribe método con soporte para sobrecarga mediante parámetros opcionales:
        - descuento: porcentaje (0 a 1)
        - catering_por_persona: costo adicional por persona
        - impuesto: IVA opcional
        """
        self.validar_parametros(duracion, **kwargs)
        costo = self._tarifa_base * duracion

        # Catering opcional
        personas = kwargs.get("personas", 0)
        catering_rate = kwargs.get("catering_por_persona", 0.0)
        costo += (personas * catering_rate)

        # Descuento
        descuento = kwargs.get("descuento", 0.0)
        if not (0.0 <= descuento <= 1.0):
            raise CalculoInconsistenteError("El descuento debe ser un valor decimal entre 0.0 y 1.0.")
        costo *= (1.0 - descuento)

        # Impuesto opcional (ej. 19%)
        impuesto = kwargs.get("impuesto", 0.0)
        costo *= (1.0 + impuesto)

        return round(costo, 2)

    def describir_servicio(self) -> str:
        proyector_str = "Con proyector 4K" if self._incluye_proyector else "Sin proyector"
        return f"Sala: {self._nombre} | Capacidad: {self._capacidad} personas | {proyector_str} | Tarifa: ${self._tarifa_base}/hr"

    def obtener_resumen(self) -> str:
        return self.describir_servicio()


class ServicioAlquilerEquipo(Servicio):
    """
    Servicio especializado de Alquiler de Equipos Tecnológicos (Servidores, Workstations, etc.).
    """
    def __init__(self, nombre: str, tarifa_base_por_dia: float, categoria_equipo: str, deposito_garantia: float):
        super().__init__(nombre, tarifa_base_por_dia)
        if deposito_garantia < 0:
            raise CalculoInconsistenteError("El depósito de garantía no puede ser negativo.")
        self._categoria = categoria_equipo
        self._deposito = deposito_garantia

    def validar_parametros(self, duracion: float, **kwargs) -> bool:
        if duracion <= 0 or duracion > 90:
            raise ReservaInvalidaError(f"El alquiler de equipos ({duracion} días) debe ser de entre 1 y 90 días.")
        return True

    def calcular_costo(self, duracion: float, **kwargs) -> float:
        """
        Sobrescribe método con sobrecarga flexible:
        - costo por días de alquiler + costo de seguro por día opcional
        - descuento por volumen si duracion > 7 días
        """
        self.validar_parametros(duracion, **kwargs)
        costo = self._tarifa_base * duracion

        # Seguro opcional por día
        requiere_seguro = kwargs.get("requiere_seguro", False)
        costo_seguro_dia = kwargs.get("costo_seguro_dia", 15.0)
        if requiere_seguro:
            costo += (costo_seguro_dia * duracion)

        # Descuento por volumen automático o manual
        if duracion >= 7:
            costo *= 0.85 # 15% descuento por semana completa

        impuesto = kwargs.get("impuesto", 0.0)
        costo *= (1.0 + impuesto)

        return round(costo, 2)

    def describir_servicio(self) -> str:
        return f"Equipo: {self._nombre} [{self._categoria}] | Garantía: ${self._deposito} | Tarifa: ${self._tarifa_base}/día"

    def obtener_resumen(self) -> str:
        return self.describir_servicio()


class ServicioAsesoriaEspecializada(Servicio):
    """
    Servicio especializado de Asesorías en Arquitectura de Software, Cloud y Ciberseguridad.
    """
    def __init__(self, nombre: str, tarifa_base_hora: float, nivel_consultor: str, especialidad: str):
        super().__init__(nombre, tarifa_base_hora)
        if nivel_consultor not in ["Junior", "Senior", "Lead", "Principal"]:
            raise ParametroFaltanteError("El nivel de consultor debe ser Junior, Senior, Lead o Principal.")
        self._nivel = nivel_consultor
        self._especialidad = especialidad

    def validar_parametros(self, duracion: float, **kwargs) -> bool:
        if duracion < 1 or duracion > 100:
            raise ReservaInvalidaError(f"La duración de asesoría ({duracion} hrs) debe ser de al menos 1 hora y máximo 100 horas.")
        return True

    def calcular_costo(self, duracion: float, **kwargs) -> float:
        """
        Cálculo con variaciones por multiplicador de nivel, recargo por urgencia y descuento corporativo.
        """
        self.validar_parametros(duracion, **kwargs)

        # Multiplicador por nivel de consultor
        multiplicadores = {"Junior": 1.0, "Senior": 1.4, "Lead": 1.8, "Principal": 2.2}
        mult = multiplicadores.get(self._nivel, 1.0)

        costo = (self._tarifa_base * mult) * duracion

        # Recargo por urgencia
        es_urgente = kwargs.get("es_urgente", False)
        if es_urgente:
            costo += 100.0  # Tarifa fija de urgencia

        # Descuento por contrato amplio
        if duracion >= 20:
            costo *= 0.90 # 10% descuento

        impuesto = kwargs.get("impuesto", 0.0)
        costo *= (1.0 + impuesto)

        return round(costo, 2)

    def describir_servicio(self) -> str:
        return f"Asesoría: {self._nombre} ({self._especialidad}) | Nivel: {self._nivel} | Tarifa base: ${self._tarifa_base}/hr"

    def obtener_resumen(self) -> str:
        return self.describir_servicio()


# ==============================================================================
# 6. INTEGRACIÓN Y CICLO DE VIDA: CLASE RESERVA
# ==============================================================================
class Reserva(EntidadBase):
    """
    Integra un Cliente, un Servicio, la duración y administra el estado de la reserva.
    Demuestra manejo avanzado de excepciones durante la confirmación y cancelación.
    """
    def __init__(self, cliente: Cliente, servicio: Servicio, duracion: float, **parametros_costo):
        super().__init__(f"Reserva de {servicio.nombre} para {cliente.nombre}")
        
        if not servicio.disponible:
            raise ServicioNoDisponibleError(f"El servicio '{servicio.nombre}' no se encuentra disponible actualmente.")

        # Validar y calcular costo antes de crear la reserva
        servicio.validar_parametros(duracion, **parametros_costo)
        
        self._cliente = cliente
        self._servicio = servicio
        self._duracion = duracion
        self._parametros_costo = parametros_costo
        self._estado = EstadoReserva.PENDIENTE
        self._costo_total = servicio.calcular_costo(duracion, **parametros_costo)
        self._motivo_cancelacion: Optional[str] = None

        # Asociar reserva al cliente
        self._cliente.agregar_reserva_al_historial(self._id)

    @property
    def estado(self) -> EstadoReserva:
        return self._estado

    @property
    def costo_total(self) -> float:
        return self._costo_total

    @property
    def cliente(self) -> Cliente:
        return self._cliente

    @property
    def servicio(self) -> Servicio:
        return self._servicio

    def confirmar(self):
        """Confirma la reserva si está en estado PENDIENTE."""
        if self._estado != EstadoReserva.PENDIENTE:
            raise OperacionNoPermitidaError(
                f"No se puede confirmar la reserva {self._id} porque su estado actual es {self._estado.name}."
            )
        self._estado = EstadoReserva.CONFIRMADA
        logger.info(f"Reserva {self._id} CONFIRMADA con éxito para cliente {self._cliente.nombre}.")

    def procesar(self):
        """Procesa y ejecuta la reserva si está CONFIRMADA."""
        try:
            if self._estado != EstadoReserva.CONFIRMADA:
                raise ValueError(f"Estado inadecuado: {self._estado.name}")
            self._estado = EstadoReserva.PROCESADA
            logger.info(f"Reserva {self._id} PROCESADA satisfactoriamente.")
        except ValueError as err:
            # Demostración de Encadenamiento de Excepciones (Exception Chaining)
            raise OperacionNoPermitidaError(
                f"Fallo al procesar la reserva {self._id}: transicion no valida."
            ) from err

    def cancelar(self, motivo: str):
        """Cancela la reserva si no ha sido procesada previamente."""
        if self._estado == EstadoReserva.PROCESADA:
            raise OperacionNoPermitidaError(
                f"No es posible cancelar la reserva {self._id} pues ya ha sido PROCESADA."
            )
        if self._estado == EstadoReserva.CANCELADA:
            raise OperacionNoPermitidaError(
                f"La reserva {self._id} ya fue cancelada anteriormente."
            )
        
        self._estado = EstadoReserva.CANCELADA
        self._motivo_cancelacion = motivo
        logger.warning(f"Reserva {self._id} CANCELADA. Motivo: {motivo}")

    def obtener_resumen(self) -> str:
        return (f"Reserva [{self._id}] | Estado: {self._estado.name} | Cliente: {self._cliente.nombre} | "
                f"Servicio: {self._servicio.nombre} | Duración: {self._duracion} | Total: ${self._costo_total:.2f}")


# ==============================================================================
# 7. GESTOR PRINCIPAL DEL SISTEMA: SISTEMA SOFTWARE FJ
# ==============================================================================
class SistemaSoftwareFJ:
    """
    Gestor central sin base de datos que administra objetos en memoria y archivos de logs.
    """
    def __init__(self):
        self._clientes: Dict[str, Cliente] = {}
        self._servicios: Dict[str, Servicio] = {}
        self._reservas: Dict[str, Reserva] = {}
        logger.info("Sistema Software FJ inicializado en memoria correctamente.")

    def registrar_cliente(self, nombre: str, email: str, telefono: str, identificacion: str) -> Cliente:
        """Crea y registra un cliente con manejo de validaciones."""
        cliente = Cliente(nombre, email, telefono, identificacion)
        self._clientes[cliente.id] = cliente
        logger.info(f"Cliente registrado con éxito: {cliente.obtener_resumen()}")
        return cliente

    def agregar_servicio(self, servicio: Servicio) -> Servicio:
        """Agrega un servicio al catálogo del sistema."""
        self._servicios[servicio.id] = servicio
        logger.info(f"Servicio agregado al catálogo: {servicio.obtener_resumen()}")
        return servicio

    def crear_reserva(self, cliente_id: str, servicio_id: str, duracion: float, **kwargs) -> Reserva:
        """Crea una reserva garantizando la existencia de las entidades."""
        if cliente_id not in self._clientes:
            raise ClienteInvalidoError(f"No existe ningún cliente registrado con el ID '{cliente_id}'.")
        if servicio_id not in self._servicios:
            raise ServicioNoDisponibleError(f"No existe el servicio solicitado con ID '{servicio_id}'.")

        cliente = self._clientes[cliente_id]
        servicio = self._servicios[servicio_id]

        reserva = Reserva(cliente, servicio, duracion, **kwargs)
        self._reservas[reserva.id] = reserva
        logger.info(f"Reserva registrada en estado PENDIENTE: {reserva.obtener_resumen()}")
        return reserva

    def obtener_reserva(self, reserva_id: str) -> Reserva:
        if reserva_id not in self._reservas:
            raise ReservaInvalidaError(f"Reserva no encontrada con ID '{reserva_id}'.")
        return self._reservas[reserva_id]

    def mostrar_estado_sistema(self):
        print("\n" + "="*80)
        print(" RESUMEN ACTUAL DEL SISTEMA (SOFTWARE FJ) ".center(80, "="))
        print("="*80)
        print(f"Total Clientes registrados : {len(self._clientes)}")
        print(f"Total Servicios en catálogo : {len(self._servicios)}")
        print(f"Total Reservas gestionadas : {len(self._reservas)}")
        print("="*80 + "\n")


# ==============================================================================
# 8. SIMULACIÓN RIGUROSA DE 10 OPERACIONES COMPLETAS
# ==============================================================================
def ejecutar_simulacion_10_operaciones():
    print("\n" + "🚀 INICIANDO SIMULACIÓN INTEGRAL EN SOFTWARE FJ 🚀".center(80, "#"))
    print("Demostrando resiliencia, manejo avanzado de excepciones y arquitectura POO sin base de datos.\n")

    sistema = SistemaSoftwareFJ()

    # Operación 1: Registro válido de cliente (ÉXITO)
    print("--- OPERACIÓN 1: Registro de Cliente Válido (Juan Pérez) ---")
    try:
        c1 = sistema.registrar_cliente("Juan Pérez", "juan.perez@fjsoftware.com", "+573001234567", "CC10203040")
        print(f"✅ ÉXITO: {c1.obtener_resumen()}")
    except SoftwareFJError as e:
        print(f"❌ FALLO CAPTURADO: {e}")
        logger.error(f"Operación 1 falló: {e}")

    # Operación 2: Intento de registro con Email Inválido (FALLO CONTROLADO)
    print("\n--- OPERACIÓN 2: Registro de Cliente con Email Inválido (María Gómez) ---")
    try:
        c_inv = sistema.registrar_cliente("María Gómez", "correo_invalido_sin_arroba", "1234567", "CC999999")
        print(f"✅ ÉXITO INESPERADO: {c_inv.obtener_resumen()}")
    except ClienteInvalidoError as e:
        print(f"🛡️ EXCEPCIÓN CAPTURADA CORRECTAMENTE: {e}")
        logger.error(f"Operación 2 detectó error de validación: {e}")

    # Operación 3: Creación de Servicio de Sala de Conferencia Válido (ÉXITO)
    print("\n--- OPERACIÓN 3: Creación de Servicio Válido (Sala de Juntas Ejecutiva) ---")
    try:
        s_sala = ServicioReservaSala("Sala de Juntas VIP", tarifa_base_por_hora=50.0, capacidad_personas=12, incluye_proyector=True)
        sistema.agregar_servicio(s_sala)
        print(f"✅ ÉXITO: {s_sala.describir_servicio()}")
    except SoftwareFJError as e:
        print(f"❌ FALLO CAPTURADO: {e}")

    # Operación 4: Intento de crear Servicio con Tarifa Inválida <= 0 (FALLO CONTROLADO)
    print("\n--- OPERACIÓN 4: Intento de Creación de Servicio con Tarifa Negativa ---")
    try:
        s_neg = ServicioReservaSala("Sala Defectuosa", tarifa_base_por_hora=-10.0, capacidad_personas=5)
        sistema.agregar_servicio(s_neg)
    except CalculoInconsistenteError as e:
        print(f"🛡️ EXCEPCIÓN CAPTURADA CORRECTAMENTE: {e}")
        logger.error(f"Operación 4 impidió creación de servicio inconsistente: {e}")

    # Operación 5: Crear Servicio de Alquiler de Equipos y Asesoría (ÉXITO)
    print("\n--- OPERACIÓN 5: Creación de Equipos y Asesorías Especializadas ---")
    try:
        s_equipo = ServicioAlquilerEquipo("Servidor GPU AI L40S", tarifa_base_por_dia=120.0, categoria_equipo="Servidores", deposito_garantia=500.0)
        s_asesoria = ServicioAsesoriaEspecializada("Asesoría Ciberseguridad Zero-Trust", tarifa_base_hora=80.0, nivel_consultor="Senior", especialidad="Ciberseguridad Cloud")
        
        sistema.agregar_servicio(s_equipo)
        sistema.agregar_servicio(s_asesoria)
        print(f"✅ ÉXITO: {s_equipo.describir_servicio()}")
        print(f"✅ ÉXITO: {s_asesoria.describir_servicio()}")
    except SoftwareFJError as e:
        print(f"❌ FALLO: {e}")

    # Operación 6: Creación Exitosa de Reserva de Sala (ÉXITO)
    print("\n--- OPERACIÓN 6: Creación y Confirmación Exitosa de Reserva (Juan Pérez -> Sala VIP) ---")
    res1 = None
    try:
        res1 = sistema.crear_reserva(c1.id, s_sala.id, duracion=4.0, personas=8, catering_por_persona=15.0, descuento=0.10, impuesto=0.19)
        print(f"✅ RESERVA CREADA: {res1.obtener_resumen()}")
        res1.confirmar()
        print(f"✅ ESTADO ACTUALIZADO: {res1.estado.name}")
    except SoftwareFJError as e:
        print(f"❌ FALLO: {e}")

    # Operación 7: Intento de Reserva con Duración Excesiva / Parámetros Fuera de Rango (FALLO CONTROLADO)
    print("\n--- OPERACIÓN 7: Intento de Reserva con Duración Inválida (100 Horas de Sala) ---")
    try:
        res_fallida = sistema.crear_reserva(c1.id, s_sala.id, duracion=100.0)
    except ReservaInvalidaError as e:
        print(f"🛡️ EXCEPCIÓN CAPTURADA CORRECTAMENTE: {e}")
        logger.error(f"Operación 7 rechazada por duración fuera de norma: {e}")

    # Operación 8: Intento de Reserva de un Servicio Desactivado / No Disponible (FALLO CONTROLADO)
    print("\n--- OPERACIÓN 8: Intento de Reserva sobre un Servicio Desactivado ---")
    try:
        s_equipo.disponible = False # Desactivar servicio
        print(f"ℹ️ Servicio '{s_equipo.nombre}' desactivado temporalmente.")
        res_desactivado = sistema.crear_reserva(c1.id, s_equipo.id, duracion=3.0)
    except ServicioNoDisponibleError as e:
        print(f"🛡️ EXCEPCIÓN CAPTURADA CORRECTAMENTE: {e}")
        logger.error(f"Operación 8 bloqueada por indisponibilidad de servicio: {e}")

    # Operación 9: Flujo Avanzado try / except / else / finally - Procesamiento de Reserva y Excepción por Transición Ilegal
    print("\n--- OPERACIÓN 9: Procesamiento con Bloque Completo try/except/else/finally y Encadenamiento ---")
    try:
        print("Lanzando flujo de procesamiento de reserva #1...")
        if res1 is not None:
            res1.procesar()
    except OperacionNoPermitidaError as e:
        print(f"❌ ERROR EN PROCESAMIENTO: {e}")
    else:
        print(f"🎉 BLOQUE ELSE EJECUTADO: La reserva {res1.id} se procesó exitosamente a estado {res1.estado.name}.")
    finally:
        print("🔒 BLOQUE FINALLY EJECUTADO: Cierre de auditoría y liberación de recursos de transacción.")

    # Sub-operación 9.1: Demostración de Transición Ilegal (Intentar cancelar reserva PROCESADA)
    print("\n--- OPERACIÓN 9.1: Intento Ilegal de Cancelar una Reserva PROCESADA (Encadenamiento) ---")
    try:
        if res1 is not None:
            res1.cancelar("Cliente cambió de opinión")
    except OperacionNoPermitidaError as e:
        print(f"🛡️ EXCEPCIÓN Y ENCADENAMIENTO CAPTURADO: {e}")
        if e.__cause__:
            print(f"   --> Causa raíz subyacente: {e.__cause__}")
        logger.error(f"Operación 9.1 impidió cancelación de reserva en estado no permitido: {e}")

    # Operación 10: Reserva de Asesoría Senior Urgente con Sobrecarga de Parámetros (ÉXITO)
    print("\n--- OPERACIÓN 10: Reserva Completa de Asesoría Senior Urgente con Sobrecarga de Parámetros ---")
    try:
        c2 = sistema.registrar_cliente("Dra. Elena Restrepo", "elena.restrepo@techcorp.org", "+573159876543", "NIT900123888")
        s_asesoria.disponible = True
        
        res2 = sistema.crear_reserva(
            c2.id, 
            s_asesoria.id, 
            duracion=25.0, # >20 hrs obtiene 10% descuento
            es_urgente=True, # Recargo $100
            impuesto=0.19
        )
        print(f"✅ RESERVA CREADA CON CÁLCULO COMPLEJO: {res2.obtener_resumen()}")
        res2.confirmar()
        res2.procesar()
        print(f"✅ RESERVA FINALIZADA SATISFACTORIAMENTE EN ESTADO: {res2.estado.name}")
    except SoftwareFJError as e:
        print(f"❌ FALLO INESPERADO: {e}")

    # Mostrar resumen final de resiliencia
    sistema.mostrar_estado_sistema()
    print("✨ SIMULACIÓN COMPLETADA SIN CRASH DEL PROGRAMA. TODOS LOS ERRORES FUERON CAPTURADOS Y LOGUEADOS. ✨\n")

if __name__ == "__main__":
    ejecutar_simulacion_10_operaciones()
