package pe.gob.inabif.sigrec.inicio.config;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import pe.gob.inabif.sigrec.inicio.service.CalentadorResumenInicio;
import pe.gob.inabif.sigrec.inicio.service.InicioResumenCache;

/**
 * SPEC 060. Toda escritura de la API (POST, PUT, PATCH, DELETE) invalida la instantánea del resumen de Inicio, de modo que el
 * siguiente ingreso ya refleje el cambio. Se invalida al terminar la petición, cuando su transacción ya se confirmó.
 */
@Configuration
@RequiredArgsConstructor
class InvalidarResumenInicio implements WebMvcConfigurer {
    private final InicioResumenCache cache;
    private final CalentadorResumenInicio calentador;

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(new HandlerInterceptor() {
            @Override
            public void afterCompletion(HttpServletRequest request, HttpServletResponse response, Object handler, Exception ex) {
                var metodo = request.getMethod();
                if (!"GET".equals(metodo) && !"HEAD".equals(metodo) && !"OPTIONS".equals(metodo)) { cache.invalidar(); calentador.programar(); }
            }
        }).addPathPatterns("/api/v1/**");
    }
}
