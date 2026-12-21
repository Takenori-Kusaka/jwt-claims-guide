package jcg;

import java.util.ArrayList;
import java.util.List;
import org.keycloak.models.ClientSessionContext;
import org.keycloak.models.KeycloakSession;
import org.keycloak.models.ProtocolMapperModel;
import org.keycloak.models.UserSessionModel;
import org.keycloak.protocol.oidc.mappers.AbstractOIDCProtocolMapper;
import org.keycloak.protocol.oidc.mappers.OIDCAccessTokenMapper;
import org.keycloak.protocol.oidc.mappers.OIDCAttributeMapperHelper;
import org.keycloak.protocol.oidc.mappers.OIDCIDTokenMapper;
import org.keycloak.protocol.oidc.mappers.UserInfoTokenMapper;
import org.keycloak.provider.ProviderConfigProperty;
import org.keycloak.representations.IDToken;

/** Measurement only (jwt-claims-guide PR #122): a protocol mapper whose setClaim always throws. */
public class ThrowingMapper extends AbstractOIDCProtocolMapper
        implements OIDCAccessTokenMapper, OIDCIDTokenMapper, UserInfoTokenMapper {
    public static final String ID = "jcg-throwing-mapper";
    private static final List<ProviderConfigProperty> PROPS = new ArrayList<>();
    static {
        OIDCAttributeMapperHelper.addIncludeInTokensConfig(PROPS, ThrowingMapper.class);
    }
    @Override public String getId() { return ID; }
    @Override public String getDisplayCategory() { return TOKEN_MAPPER_CATEGORY; }
    @Override public String getDisplayType() { return "JCG throwing mapper"; }
    @Override public String getHelpText() { return "Always throws (measurement only)"; }
    @Override public List<ProviderConfigProperty> getConfigProperties() { return PROPS; }
    @Override
    protected void setClaim(IDToken token, ProtocolMapperModel mappingModel, UserSessionModel userSession,
                            KeycloakSession keycloakSession, ClientSessionContext clientSessionCtx) {
        throw new IllegalStateException("jcg-throwing-mapper: deliberate failure");
    }
}
